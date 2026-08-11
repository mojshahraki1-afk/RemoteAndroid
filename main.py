import threading
import socket
import struct
import io

from kivy.config import Config

# Force landscape before the Window is created
Config.set("graphics", "orientation", "landscape")

from kivy.app import App
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage

from remote_client import RemoteClient


class RemoteAndroidApp(App):

    def build(self):

        # Landscape
        try:
            Window.rotation = 0
        except Exception:
            pass

        self.client = RemoteClient()

        self.screen_image = None
        self.connect_button = None
        self.disconnect_button = None
        self.status = None
        self.server_name = None

        # ==========================================
        # Main layout
        # ==========================================

        main_layout = BoxLayout(
            orientation="vertical",
            spacing=0,
            padding=0
        )

        # ==========================================
        # Control bar
        # ==========================================

        control_bar = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=70,
            spacing=8,
            padding=[8, 8, 8, 8]
        )

        # ==========================================
        # Server name
        # ==========================================

        self.server_name = TextInput(
            text="MojPC",
            multiline=False,
            font_size=20,
            size_hint_x=0.30,
            padding=[12, 10],
            write_tab=False,
            readonly=False
        )

        control_bar.add_widget(
            self.server_name
        )

        # ==========================================
        # Connect button
        # ==========================================

        self.connect_button = Button(
            text="Connect",
            font_size=20,
            size_hint_x=0.20,
            disabled=False
        )

        self.connect_button.bind(
            on_press=self.connect
        )

        control_bar.add_widget(
            self.connect_button
        )

        # ==========================================
        # Disconnect button
        # ==========================================

        self.disconnect_button = Button(
            text="Disconnect",
            font_size=20,
            size_hint_x=0.20,
            disabled=True
        )

        self.disconnect_button.bind(
            on_press=self.disconnect
        )

        control_bar.add_widget(
            self.disconnect_button
        )

        # ==========================================
        # Status
        # ==========================================

        self.status = Label(
            text="Ready",
            font_size=18,
            size_hint_x=0.30,
            halign="center",
            valign="middle"
        )

        self.status.bind(
            size=self._update_status_text_size
        )

        control_bar.add_widget(
            self.status
        )

        main_layout.add_widget(
            control_bar
        )

        # ==========================================
        # Remote screen
        # ==========================================

        self.screen_image = Image(
            allow_stretch=True,
            keep_ratio=True
        )

        main_layout.add_widget(
            self.screen_image
        )

        # ==========================================
        # Android touch / focus
        # ==========================================

        Clock.schedule_once(
            self.prepare_ui,
            0.2
        )

        return main_layout

    # ==============================================
    # UI preparation
    # ==============================================

    def prepare_ui(self, dt):

        try:
            self.server_name.focus = False
        except Exception:
            pass

        try:
            Window.bind(
                on_keyboard=self.on_keyboard
            )
        except Exception:
            pass

    # ==============================================
    # Status text size
    # ==============================================

    def _update_status_text_size(self, instance, value):

        self.status.text_size = (
            self.status.width,
            self.status.height
        )

    # ==============================================
    # Android keyboard handling
    # ==============================================

    def on_keyboard(self, window, key, scancode, codepoint, modifiers):

        # Enter key
        if key in (13, 271):

            if self.server_name.focus:

                self.server_name.focus = False

                Clock.schedule_once(
                    lambda dt: self.connect(None),
                    0.05
                )

                return True

        return False

    # ==============================================
    # Connect button
    # ==============================================

    def connect(self, button=None):

        if self.client.connected:
            return

        name = self.server_name.text.strip()

        if not name:

            self.status.text = "Enter server name"

            try:
                self.server_name.focus = True
            except Exception:
                pass

            return

        # Prevent double connection attempts
        self.connect_button.disabled = True

        self.status.color = (
            1,
            1,
            1,
            1
        )

        self.status.text = (
            "Searching for "
            + name
            + "..."
        )

        threading.Thread(
            target=self.connect_thread,
            args=(name,),
            daemon=True
        ).start()

    # ==============================================
    # Connection thread
    # ==============================================

    def connect_thread(self, name):

        try:

            success, message = self.client.connect(
                name
            )

        except Exception as error:

            success = False
            message = str(error)

        Clock.schedule_once(
            lambda dt:
            self.connection_result(
                success,
                message
            )
        )

    # ==============================================
    # Connection result
    # ==============================================

    def connection_result(
        self,
        success,
        message
    ):

        if success:

            self.status.text = (
                "CONNECTED\n"
                + str(message)
            )

            self.status.color = (
                0.2,
                1,
                0.2,
                1
            )

            self.connect_button.disabled = True

            self.disconnect_button.disabled = False

            # Start receiving screen
            threading.Thread(
                target=self.receive_screen,
                daemon=True
            ).start()

        else:

            self.status.text = str(message)

            self.status.color = (
                1,
                0.2,
                0.2,
                1
            )

            self.connect_button.disabled = False

            self.disconnect_button.disabled = True

    # ==============================================
    # Receive screen
    # ==============================================

    def receive_screen(self):

        sock = self.client.sock

        if sock is None:
            return

        try:

            while self.client.connected:

                # ----------------------------------
                # Receive image size
                # ----------------------------------

                header = self.recv_exact(
                    sock,
                    4
                )

                if not header:
                    break

                image_size = struct.unpack(
                    ">I",
                    header
                )[0]

                # ----------------------------------
                # Safety check
                # ----------------------------------

                if image_size <= 0:
                    break

                if image_size > 50 * 1024 * 1024:

                    print(
                        "Invalid image size:",
                        image_size
                    )

                    break

                # ----------------------------------
                # Receive JPEG
                # ----------------------------------

                data = self.recv_exact(
                    sock,
                    image_size
                )

                if not data:
                    break

                # ----------------------------------
                # Update screen
                # ----------------------------------

                Clock.schedule_once(
                    lambda dt, frame=data:
                    self.show_frame(frame)
                )

        except Exception as error:

            print(
                "Screen receive error:",
                error
            )

        finally:

            self.client.connected = False

            Clock.schedule_once(
                lambda dt:
                self.connection_lost()
            )

    # ==============================================
    # Receive exact bytes
    # ==============================================

    def recv_exact(
        self,
        sock,
        size
    ):

        data = bytearray()

        while len(data) < size:

            try:

                chunk = sock.recv(
                    size - len(data)
                )

            except Exception:

                return None

            if not chunk:
                return None

            data.extend(
                chunk
            )

        return bytes(data)

    # ==============================================
    # Display frame
    # ==============================================

    def show_frame(self, data):

        if not self.client.connected:
            return

        try:

            texture = CoreImage(
                io.BytesIO(data),
                ext="jpg"
            ).texture

            self.screen_image.texture = texture

        except Exception as error:

            print(
                "Frame error:",
                error
            )

    # ==============================================
    # Disconnect
    # ==============================================

    def disconnect(self, button=None):

        try:

            self.client.disconnect()

        except Exception as error:

            print(
                "Disconnect error:",
                error
            )

        self.screen_image.texture = None

        self.status.text = "Disconnected"

        self.status.color = (
            1,
            0.5,
            0.2,
            1
        )

        self.connect_button.disabled = False

        self.disconnect_button.disabled = True

    # ==============================================
    # Connection lost
    # ==============================================

    def connection_lost(self):

        self.screen_image.texture = None

        self.status.text = "Connection lost"

        self.status.color = (
            1,
            0.2,
            0.2,
            1
        )

        self.connect_button.disabled = False

        self.disconnect_button.disabled = True

    # ==============================================
    # App closing
    # ==============================================

    def on_stop(self):

        try:

            self.client.disconnect()

        except Exception:
            pass


# ==============================================
# Start application
# ==============================================

if __name__ == "__main__":

    RemoteAndroidApp().run()
