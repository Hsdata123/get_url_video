# UI界面模块

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QListWidget, QListWidgetItem, QLabel, QProgressBar,
    QFileDialog, QLineEdit, QTextEdit, QGroupBox,
    QMessageBox, QFrame
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QColor, QFont
from downloader import DownloadManager
import os

class MainWindow(QWidget):
    """主窗口"""

    def __init__(self):
        super().__init__()
        self.download_manager = None
        self.urls = []
        self.init_ui()

    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle('视频批量下载工具')
        self.setGeometry(100, 100, 800, 600)
        self.setMinimumSize(600, 450)

        # 主布局
        main_layout = QVBoxLayout()
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(15, 15, 15, 15)

        # 顶部工具栏
        toolbar = self.create_toolbar()
        main_layout.addLayout(toolbar)

        # URL列表区域
        url_group = self.create_url_group()
        main_layout.addWidget(url_group, 3)

        # 保存路径设置
        path_layout = self.create_path_setting()
        main_layout.addLayout(path_layout)

        # 日志区域
        log_group = self.create_log_group()
        main_layout.addWidget(log_group, 2)

        self.setLayout(main_layout)

        # 设置样式
        self.set_style()

    def create_toolbar(self):
        """创建工具栏"""
        layout = QHBoxLayout()

        self.btn_select_file = QPushButton('📂 选择文件')
        self.btn_select_file.setFixedHeight(40)
        self.btn_select_file.clicked.connect(self.select_file)

        self.btn_start = QPushButton('▶ 开始下载')
        self.btn_start.setFixedHeight(40)
        self.btn_start.setEnabled(False)
        self.btn_start.clicked.connect(self.start_download)

        self.btn_stop = QPushButton('⏹ 停止下载')
        self.btn_stop.setFixedHeight(40)
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self.stop_download)

        self.btn_clear = QPushButton('🗑 清空')
        self.btn_clear.setFixedHeight(40)
        self.btn_clear.clicked.connect(self.clear_list)

        layout.addWidget(self.btn_select_file)
        layout.addWidget(self.btn_start)
        layout.addWidget(self.btn_stop)
        layout.addWidget(self.btn_clear)
        layout.addStretch()

        return layout

    def create_url_group(self):
        """创建URL列表区域"""
        group = QGroupBox('URL列表')
        layout = QVBoxLayout()

        self.url_list = QListWidget()
        self.url_list.setAlternatingRowColors(True)

        layout.addWidget(self.url_list)
        group.setLayout(layout)

        return group

    def create_path_setting(self):
        """创建保存路径设置"""
        layout = QHBoxLayout()

        label = QLabel('保存目录:')
        label.setStyleSheet('font-weight: bold;')

        self.path_input = QLineEdit()
        default_path = os.path.join(os.path.expanduser('~'), 'Downloads')
        self.path_input.setText(default_path)
        self.path_input.setReadOnly(True)

        self.btn_browse = QPushButton('浏览...')
        self.btn_browse.clicked.connect(self.browse_path)

        layout.addWidget(label)
        layout.addWidget(self.path_input, 1)
        layout.addWidget(self.btn_browse)

        return layout

    def create_log_group(self):
        """创建日志区域"""
        group = QGroupBox('日志输出')
        layout = QVBoxLayout()

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFont(QFont('Consolas', 10))

        layout.addWidget(self.log_text)
        group.setLayout(layout)

        return group

    def set_style(self):
        """设置样式"""
        self.setStyleSheet("""
            QWidget {
                background-color: #F5F5F5;
            }
            QGroupBox {
                font-weight: bold;
                border: 1px solid #CCCCCC;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 14px;
                padding: 5px 15px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
            QPushButton:disabled {
                background-color: #BDBDBD;
                color: #757575;
            }
            QPushButton:pressed {
                background-color: #0D47A1;
            }
            QListWidget {
                background-color: white;
                border: 1px solid #CCCCCC;
                border-radius: 3px;
            }
            QListWidget::item {
                padding: 5px;
            }
            QListWidget::item:alternate {
                background-color: #FAFAFA;
            }
            QTextEdit {
                background-color: #263238;
                color: #AEEA00;
                border: 1px solid #CCCCCC;
                border-radius: 3px;
            }
            QLineEdit {
                border: 1px solid #CCCCCC;
                border-radius: 3px;
                padding: 5px;
            }
            QLabel {
                font-size: 14px;
            }
        """)

    def select_file(self):
        """选择文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            '选择URL文件',
            '',
            '文本文件 (*.txt);;所有文件 (*.*)'
        )

        if file_path:
            self.load_urls(file_path)

    def load_urls(self, file_path):
        """加载URL列表"""
        self.urls = []
        self.url_list.clear()

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            valid_count = 0
            invalid_count = 0

            for line in lines:
                url = line.strip()
                # 跳过空行和注释行
                if not url or url.startswith('#'):
                    continue

                # 验证URL格式
                if url.startswith('http://') or url.startswith('https://'):
                    self.urls.append(url)
                    self.add_url_item(url, 'waiting')
                    valid_count += 1
                else:
                    invalid_count += 1

            self.log(f'文件加载完成: {file_path}')
            self.log(f'有效URL: {valid_count} 个')
            if invalid_count > 0:
                self.log(f'无效URL: {invalid_count} 个', 'error')

            self.btn_start.setEnabled(len(self.urls) > 0)

        except FileNotFoundError:
            self.log_error('文件不存在')
            QMessageBox.critical(self, '错误', '文件不存在')
        except Exception as e:
            self.log_error(f'读取文件失败: {str(e)}')
            QMessageBox.critical(self, '错误', f'读取文件失败: {str(e)}')

    def add_url_item(self, url, status='waiting'):
        """添加URL列表项"""
        item = QListWidgetItem(url)

        # 设置状态颜色
        if status == 'waiting':
            item.setForeground(QColor('#757575'))
            item.setData(Qt.UserRole, 'waiting')
        elif status == 'downloading':
            item.setForeground(QColor('#2196F3'))
            item.setData(Qt.UserRole, 'downloading')
        elif status == 'success':
            item.setForeground(QColor('#4CAF50'))
            item.setData(Qt.UserRole, 'success')
        elif status == 'error':
            item.setForeground(QColor('#F44336'))
            item.setData(Qt.UserRole, 'error')

        self.url_list.addItem(item)

    def browse_path(self):
        """浏览保存目录"""
        directory = QFileDialog.getExistingDirectory(
            self,
            '选择保存目录',
            self.path_input.text()
        )

        if directory:
            self.path_input.setText(directory)

    def start_download(self):
        """开始下载"""
        if not self.urls:
            QMessageBox.warning(self, '警告', '没有可下载的URL')
            return

        save_path = self.path_input.text()
        if not os.path.exists(save_path):
            try:
                os.makedirs(save_path)
            except Exception as e:
                self.log_error(f'创建目录失败: {str(e)}')
                QMessageBox.critical(self, '错误', f'创建目录失败: {str(e)}')
                return

        # 创建下载管理器
        self.download_manager = DownloadManager(self.urls, save_path)

        # 连接信号
        self.download_manager.progress_signal.connect(self.on_progress)
        self.download_manager.complete_signal.connect(self.on_complete)
        self.download_manager.error_signal.connect(self.on_error)
        self.download_manager.all_complete_signal.connect(self.on_all_complete)

        # 禁用按钮
        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.btn_select_file.setEnabled(False)

        # 更新列表状态
        for i in range(self.url_list.count()):
            item = self.url_list.item(i)
            item.setForeground(QColor('#757575'))

        # 开始下载
        self.download_manager.start()
        self.log('=' * 40)
        self.log('[开始下载任务]')
        self.log(f'保存目录: {save_path}')
        self.log(f'总URL数: {len(self.urls)}')
        self.log('=' * 40)

    def stop_download(self):
        """停止下载"""
        if self.download_manager:
            self.download_manager.stop()
            self.log('[用户停止了下载]')

        # 恢复按钮状态
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.btn_select_file.setEnabled(True)

    def clear_list(self):
        """清空列表"""
        self.url_list.clear()
        self.urls = []
        self.btn_start.setEnabled(False)
        self.log('[已清空列表]')

    def on_progress(self, index, url, progress, speed):
        """下载进度回调"""
        item = self.url_list.item(index)
        if item:
            # 计算已下载大小
            downloaded = progress['downloaded']
            total = progress['total']
            percent = progress['percent']

            display_text = f'{url} [{percent:.1f}%  {speed}]'
            item.setText(display_text)
            item.setForeground(QColor('#2196F3'))

    def on_complete(self, index, url, file_path):
        """单个下载完成回调"""
        item = self.url_list.item(index)
        if item:
            filename = os.path.basename(file_path)
            item.setText(f'[OK] {filename}')
            item.setForeground(QColor('#4CAF50'))

        self.log(f'[成功] {url}')

    def on_error(self, index, url, error_msg):
        """下载错误回调"""
        item = self.url_list.item(index)
        if item:
            item.setText(f'[X] {url} - {error_msg}')
            item.setForeground(QColor('#F44336'))

        self.log_error(f'[失败] {url} - {error_msg}')

    def on_all_complete(self, success_count, failed_count, total_time):
        """全部下载完成回调"""
        self.log('=' * 40)
        self.log('[下载统计]')
        self.log(f'成功: {success_count} 个')
        self.log(f'失败: {failed_count} 个')
        self.log(f'耗时: {total_time:.1f} 秒')
        self.log('=' * 40)

        # 恢复按钮状态
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.btn_select_file.setEnabled(True)

        # 显示完成消息
        if failed_count == 0:
            QMessageBox.information(
                self,
                '下载完成',
                f'全部下载完成！\n\n'
                f'成功: {success_count} 个\n'
                f'失败: {failed_count} 个\n'
                f'耗时: {total_time:.1f} 秒'
            )
        else:
            QMessageBox.warning(
                self,
                '下载完成',
                f'下载完成！\n\n'
                f'成功: {success_count} 个\n'
                f'失败: {failed_count} 个\n'
                f'耗时: {total_time:.1f} 秒'
            )

    def log(self, message, level='info'):
        """输出日志"""
        self.log_text.append(message)

    def log_error(self, message):
        """输出错误日志"""
        self.log(f'❌ {message}')
