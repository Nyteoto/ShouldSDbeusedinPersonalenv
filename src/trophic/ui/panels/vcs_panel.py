from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from trophic.vcs.diff import diff_projects
from trophic.vcs.repo import Repo
from trophic.vcs.snapshot import project_to_tree


class VCSPanel(QWidget):
    """Branches list, log, commit/branch/checkout buttons, and a one-click
    'Diff against last commit' that pops a summary dialog. Persistence is
    on disk via the Repo's root."""

    checkoutRequested = pyqtSignal()  # main window listens to refresh canvas

    def __init__(self, repo: Repo):
        super().__init__()
        self.repo = repo

        self.branches = QListWidget()
        self.log = QListWidget()
        self.commit_btn = QPushButton("Commit…")
        self.branch_btn = QPushButton("New branch…")
        self.checkout_btn = QPushButton("Checkout")
        self.diff_btn = QPushButton("Diff vs last")
        self.commit_btn.clicked.connect(self._on_commit)
        self.branch_btn.clicked.connect(self._on_branch)
        self.checkout_btn.clicked.connect(self._on_checkout)
        self.diff_btn.clicked.connect(self._on_diff)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.addWidget(QLabel("Branches"))
        layout.addWidget(self.branches, 1)
        row = QHBoxLayout()
        row.addWidget(self.checkout_btn)
        row.addWidget(self.branch_btn)
        layout.addLayout(row)
        layout.addWidget(QLabel("History"))
        layout.addWidget(self.log, 2)
        row2 = QHBoxLayout()
        row2.addWidget(self.commit_btn)
        row2.addWidget(self.diff_btn)
        layout.addLayout(row2)

        self.refresh()

    def refresh(self) -> None:
        self.branches.clear()
        current = self.repo.current_branch()
        for name, h in sorted(self.repo.list_branches().items()):
            label = f"* {name}  {h[:7]}" if name == current else f"  {name}  {h[:7]}"
            it = QListWidgetItem(label)
            it.setData(Qt.ItemDataRole.UserRole, name)
            self.branches.addItem(it)

        self.log.clear()
        for h, c in self.repo.log(limit=200):
            mark = "●" if self.repo.head_commit() == h else "○"
            self.log.addItem(f"{mark} {h[:7]}  {c.message}")

    # ---- handlers ------------------------------------------------------
    def _on_commit(self) -> None:
        msg, ok = QInputDialog.getText(self, "Commit", "Message:")
        if not ok or not msg.strip():
            return
        self.repo.commit(msg.strip())
        self.refresh()

    def _on_branch(self) -> None:
        if self.repo.head_commit() is None:
            QMessageBox.information(self, "No commits", "Make at least one commit first.")
            return
        name, ok = QInputDialog.getText(self, "New branch", "Name:")
        if not ok or not name.strip():
            return
        try:
            self.repo.branch(name.strip())
        except ValueError as e:
            QMessageBox.warning(self, "Branch exists", str(e))
            return
        self.refresh()

    def _on_checkout(self) -> None:
        item = self.branches.currentItem()
        if item is None:
            return
        name = item.data(Qt.ItemDataRole.UserRole)
        try:
            self.repo.checkout(name)
        except KeyError as e:
            QMessageBox.warning(self, "Checkout failed", str(e))
            return
        self.checkoutRequested.emit()
        self.refresh()

    def _on_diff(self) -> None:
        head = self.repo.head_commit()
        if head is None:
            QMessageBox.information(self, "No commits", "Nothing to diff against — commit first.")
            return
        prev_tree = self.repo.get_tree(self.repo.get_commit(head).tree_hash)
        live_tree = project_to_tree(self.repo.project)
        d = diff_projects(prev_tree, live_tree)
        if d.is_empty():
            QMessageBox.information(self, "Diff", "No changes since last commit.")
            return
        # Render a human-readable list
        lines = [f"Summary: {d.summary()}", ""]
        for r in d.relationships_added:
            lines.append(f"+ rel  {r['source'][:6]}→{r['target'][:6]}  {r['operator']} {r['magnitude']:g} every {r['period']}")
        for r in d.relationships_removed:
            lines.append(f"- rel  {r['source'][:6]}→{r['target'][:6]}")
        for prev, new in d.relationships_retargeted:
            lines.append(f"~ rel retargeted  was {prev['target'][:6]}, now {new['target'][:6]}")
        for prev, new in d.relationships_tuned:
            lines.append(
                f"~ rel tuned  {prev['operator']}{prev['magnitude']:g}/{prev['period']} → "
                f"{new['operator']}{new['magnitude']:g}/{new['period']}"
            )
        for n in d.nodes_added:
            lines.append(f"+ node  {n['name']}")
        for n in d.nodes_removed:
            lines.append(f"- node  {n['name']}")
        for prev, new in d.nodes_renamed:
            lines.append(f"~ node renamed  {prev['name']} → {new['name']}")
        for d_ in d.definitions_added:
            lines.append(f"+ def   {d_['name']} (= {d_['value']:g})")
        for d_ in d.definitions_removed:
            lines.append(f"- def   {d_['name']}")
        for prev, new in d.definitions_renamed:
            lines.append(f"~ def renamed  {prev['name']} → {new['name']}")
        for prev, new in d.definition_values_changed:
            lines.append(f"~ def {new['name']}  {prev['value']:g} → {new['value']:g}")
        QMessageBox.information(self, "Diff", "\n".join(lines))
