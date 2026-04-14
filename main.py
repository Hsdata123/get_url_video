# 视频批量下载工具
# 主程序入口

import sys
from PyQt5.QtWidgets import QApplication, QMessageBox
from ui import MainWindow
from downloader import DownloadManager
import os

def setup_logging():
    """初始化日志"""
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('app.log', encoding='utf-8'),
            logging.StreamHandler()
        ]
    )

def main():
    """主函数"""
    setup_logging()

    # 创建应用程序
    app = QApplication(sys.argv)
    app.setStyle('Fusion')

    # 设置应用程序信息
    app.setApplicationName('视频批量下载工具')
    app.setApplicationVersion('1.0.0')

    # 创建主窗口
    window = MainWindow()
    window.show()

    # 显示欢迎信息
    QMessageBox.information(
        window,
        '欢迎使用',
        '视频批量下载工具\n\n'
        '使用方法:\n'
        '1. 点击"选择文件"按钮，选择包含URL的TXT文件\n'
        '2. 设置保存目录（可选）\n'
        '3. 点击"开始下载"按钮\n\n'
        'TXT文件格式: 每行一个URL链接'
    )

    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
