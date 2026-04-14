# 下载管理器模块

import os
import time
import requests
from PyQt5.QtCore import QThread, pyqtSignal
from urllib.parse import urlparse, unquote


class DownloadTask(QThread):
    """下载任务线程"""

    progress_signal = pyqtSignal(int, str, dict, str)  # index, url, progress, speed
    complete_signal = pyqtSignal(int, str, str)  # index, url, file_path
    error_signal = pyqtSignal(int, str, str)  # index, url, error_msg

    def __init__(self, url, save_path, index):
        super().__init__()
        self.url = url
        self.save_path = save_path
        self.index = index
        self.running = True
        self.is_error = False

    def run(self):
        """执行下载"""
        try:
            # 获取文件名
            filename = self.get_filename()
            file_path = os.path.join(self.save_path, filename)

            # 处理文件名冲突
            file_path = self.handle_filename_conflict(file_path)

            # 开始下载
            self.download_file(file_path)

        except Exception as e:
            self.is_error = True
            self.error_signal.emit(self.index, self.url, str(e))

    def get_filename(self):
        """从URL获取文件名"""
        from urllib.parse import parse_qs

        parsed = urlparse(self.url)

        # 优先使用vid参数
        params = parse_qs(parsed.query)
        if 'vid' in params and params['vid']:
            filename = f"vid_{params['vid'][0]}.mp4"
        elif 'id' in params and params['id']:
            filename = f"vid_{params['id'][0]}.mp4"
        else:
            # 使用URL路径中的文件名
            filename = unquote(parsed.path.split('/')[-1])
            if not filename or '.' not in filename:
                # 使用默认名
                filename = f'video_{self.index + 1}.mp4'

        return filename

    def handle_filename_conflict(self, file_path):
        """处理文件名冲突"""
        if os.path.exists(file_path):
            name, ext = os.path.splitext(file_path)
            counter = 1
            while os.path.exists(file_path):
                file_path = f'{name}_{counter}{ext}'
                counter += 1
        return file_path

    def download_file(self, file_path):
        """下载文件"""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        try:
            response = requests.get(self.url, headers=headers, stream=True, timeout=30)
            response.raise_for_status()

            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0
            start_time = time.time()

            with open(file_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if not self.running:
                        # 用户停止下载
                        f.close()
                        if os.path.exists(file_path):
                            os.remove(file_path)
                        self.error_signal.emit(self.index, self.url, '用户停止下载')
                        return

                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)

                        # 计算速度和进度
                        if total_size > 0:
                            percent = (downloaded / total_size) * 100
                            elapsed = time.time() - start_time
                            speed = downloaded / elapsed / 1024 if elapsed > 0 else 0

                            progress = {
                                'downloaded': downloaded,
                                'total': total_size,
                                'percent': percent
                            }

                            speed_str = f'{speed:.1f} KB/s'
                            self.progress_signal.emit(self.index, self.url, progress, speed_str)

            # 下载完成
            self.complete_signal.emit(self.index, self.url, file_path)

        except requests.exceptions.Timeout:
            self.is_error = True
            self.error_signal.emit(self.index, self.url, '连接超时')
        except requests.exceptions.ConnectionError:
            self.is_error = True
            self.error_signal.emit(self.index, self.url, '连接失败')
        except requests.exceptions.HTTPError as e:
            self.is_error = True
            self.error_signal.emit(self.index, self.url, f'HTTP错误: {e.response.status_code}')
        except Exception as e:
            self.is_error = True
            self.error_signal.emit(self.index, self.url, str(e))

    def stop(self):
        """停止下载"""
        self.running = False


class DownloadManager(QThread):
    """下载管理器"""

    progress_signal = pyqtSignal(int, str, dict, str)
    complete_signal = pyqtSignal(int, str, str)
    error_signal = pyqtSignal(int, str, str)
    all_complete_signal = pyqtSignal(int, int, float)

    def __init__(self, urls, save_path):
        super().__init__()
        self.urls = urls
        self.save_path = save_path

        self.tasks = []
        self.running = True
        self.success_count = 0
        self.failed_count = 0
        self.start_time = time.time()

    def run(self):
        """开始下载"""
        self.running = True
        self.success_count = 0
        self.failed_count = 0
        self.start_time = time.time()

        # 创建下载任务
        for i, url in enumerate(self.urls):
            task = DownloadTask(url, self.save_path, i)
            task.progress_signal.connect(self.on_progress)
            task.complete_signal.connect(self.on_complete)
            task.error_signal.connect(self.on_error)
            self.tasks.append(task)
            task.start()

        # 等待所有下载任务完成
        for task in self.tasks:
            task.wait()

        # 重新统计最终结果
        success = 0
        failed = 0
        for task in self.tasks:
            if hasattr(task, 'is_error') and task.is_error:
                failed += 1
            else:
                success += 1

        # 发送完成信号
        total_time = time.time() - self.start_time
        self.all_complete_signal.emit(success, failed, total_time)

    def stop(self):
        """停止所有下载"""
        self.running = False
        for task in self.tasks:
            task.stop()
        # 等待线程结束
        self.wait()

    def on_progress(self, index, url, progress, speed):
        """处理进度"""
        if self.running:
            self.progress_signal.emit(index, url, progress, speed)

    def on_complete(self, index, url, file_path):
        """处理单个完成"""
        self.success_count += 1
        self.complete_signal.emit(index, url, file_path)

    def on_error(self, index, url, error_msg):
        """处理错误"""
        self.failed_count += 1
        self.error_signal.emit(index, url, error_msg)
