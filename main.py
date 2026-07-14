from PyQt5.QtWidgets import QLabel, QApplication
from PyQt5.QtGui import QMovie, QIcon
from PyQt5.QtCore import Qt, pyqtSignal, QThread, QTimer
from pynput import keyboard
import sys
import random
import os

def resource_path(relative_path):
    # maintains logic to find the correct path for resources, especially when packaged with PyInstaller
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

class KeyListenerThread(QThread):
    key_pressed = pyqtSignal(object, bool) 
    key_released = pyqtSignal(object)

    def run(self):
        from pynput import keyboard
        self.pressed_modifiers = set()
        
        # modifier+enter
        modifier_keys = {
            keyboard.Key.ctrl, keyboard.Key.ctrl_l, keyboard.Key.ctrl_r,
            keyboard.Key.shift, keyboard.Key.shift_l, keyboard.Key.shift_r,
            keyboard.Key.alt, keyboard.Key.alt_l, keyboard.Key.alt_r,
            keyboard.Key.cmd, keyboard.Key.cmd_l, keyboard.Key.cmd_r
        }

        def on_press(key):
            if key in modifier_keys:
                self.pressed_modifiers.add(key)
            
            is_plain_enter = False
            if key == keyboard.Key.enter and not self.pressed_modifiers:
                is_plain_enter = True # True only if it's purely Enter

            self.key_pressed.emit(key, is_plain_enter)

        def on_release(key):
            if key in modifier_keys and key in self.pressed_modifiers:
                self.pressed_modifiers.remove(key)
            
            self.key_released.emit(key)

        listener = keyboard.Listener(on_press=on_press, on_release=on_release)
        listener.start()
        listener.join()

class kiryu_type(QLabel):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Kiryu Type")
        self.setWindowIcon(QIcon(resource_path("icon.png")))
        
        # PiP window settings
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        self.setFixedSize(500, 300) 
        self.move(100, 100)
        self.setScaledContents(True)
        
        self.movie = None
        self.current_state = None
        self.wait_for_finish = False
        
        self.show()
        self.change_animation("idle.gif")
        
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.on_movie_finished)
        self._drag_pos = None

    def change_animation(self, gif_file, wait_finish=False):
        if self.wait_for_finish:
            return
        if self.current_state == gif_file:
            return
            
        if self.movie:
            self.movie.stop()
            try:
                self.movie.finished.disconnect(self.on_movie_finished)
            except Exception:
                pass
                
        self.movie = QMovie(resource_path(gif_file))
        self.setMovie(self.movie)
        self.movie.start()
        self.current_state = gif_file
        self.wait_for_finish = wait_finish

        if wait_finish:
            # Important: stop previous timer if we interrupt an animation
            self.timer.stop()
            if gif_file == "done.gif":
                # Hardcoded 2900ms for done.gif
                duration = 2900
            else:
                # Calc duration dynamically for typing animations
                duration = self.movie.frameCount() * self.movie.nextFrameDelay()
            self.timer.start(duration)

    def on_movie_finished(self):
        self.wait_for_finish = False
        self.change_animation("idle.gif")

    # Custom drag logic since we removed the window title bar
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and self._drag_pos is not None:
            self.move(event.globalPos() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None


app = QApplication(sys.argv)
overlay = kiryu_type()

def handle_key_press(key, is_plain_enter):
    try:
        if overlay.wait_for_finish:
            return
            
        if is_plain_enter:
            overlay.change_animation("done.gif", wait_finish=True)
        else:
            gif = random.choice(["left_typing.gif", "right_typing.gif"])
            overlay.change_animation(gif, wait_finish=True)
    except Exception:
        pass

def handle_key_release(key):
    if not overlay.wait_for_finish:
        overlay.change_animation("idle.gif")

key_thread = KeyListenerThread()
key_thread.key_pressed.connect(handle_key_press, type=Qt.QueuedConnection)
key_thread.key_released.connect(handle_key_release, type=Qt.QueuedConnection)
key_thread.start()

sys.exit(app.exec_())