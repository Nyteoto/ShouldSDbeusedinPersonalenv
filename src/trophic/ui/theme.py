from __future__ import annotations

DARK_QSS = """
QMainWindow, QWidget { background: #1e1f22; color: #e6e6e6; }
QToolBar { background: #2b2d31; border: 0; padding: 4px; spacing: 6px; }
QPushButton { background: #3a3d44; color: #e6e6e6; border: 1px solid #4b4f57;
              padding: 4px 10px; border-radius: 4px; }
QPushButton:hover { background: #4a4e57; }
QPlainTextEdit, QTextEdit { background: #16171a; color: #e6e6e6; border: 0;
                            font-family: 'JetBrains Mono', Consolas, monospace; font-size: 13px; }
QStatusBar { background: #16171a; color: #9aa0a6; }
QGraphicsView { background: #121316; border: 0; }
QListView, QListWidget { background: #16171a; border: 1px solid #2b2d31; }
QSplitter::handle { background: #2b2d31; }
"""
