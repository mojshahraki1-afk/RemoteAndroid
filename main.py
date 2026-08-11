import threading
import socket
import struct
import io

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.window import Window

from remote_client import RemoteClient


class RemoteAndroidApp(App):

    def build(self):

        # ==========================================
        # Force Portrait
        # ==========================================

        try:
            Window.rotation = 0
        except Exception:
            pass

        Window.softinput_mode = "below_target"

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
        # Remote screen
        # ==========================================

        self.screen_image = Image(
            allow_stretch=True,
            keep_ratio=True,
            size_hint_y=1
        )

        main_layout.add_widget(
            self.screen_image
        )

        # ==========================================
        # Bottom control bar
        # ==========================================

        control_bar = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=180,
            spacing=8,
            padding=8
        )

        # ==========================================
        # Server name
        # ==========================================

        self.server_name = TextInput(
            text="MojPC",
            multiline=False,
            font_size=20,
            size_hint_y=None,
            height=50,
            padding=[12, 10],
            write_tab=False
        )

        control_bar.add_widget(
            self.server_name
        )

        # ==========================================
        # Buttons
        # ==========================================

        buttons_layout = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=55,
            spacing=8
        )

        # ==========================================
        # Connect
        # ==========================================

        self.connect_button = Button(
            text="Connect",
            font_size=20
        )

        self.connect_button.bind(
            on_release=self.connect
        )

        buttons_layout.add_widget(
            self.connect_button
        )

        # ==========================================
        # Disconnect
        # ==========================================

        self.disconnect_button = Button(
            text="Disconnect",
            font_size=20,
            disabled=True
        )

        self.disconnect_button.bind(
            on_release=self.disconnect
        )

        buttons_layout.add_widget(
            self.disconnect_button
        )

        control_bar.add_widget(
            buttons_layout
        )

        # ==========================================
        # Status
        # ==========================================

        self.status = Label(
            text="Ready",
            font_size=17,
            size_hint_y=None,
            height=55,
            halign="center",
            valign="middle"
        )

        self.status.bind(
            size=lambda instance, value:
            setattr(instance, "text_size", value)
        )

        control_bar.add_widget(
            self.status
        )

        # Add controls to bottom
        main_layout.add_widget(
            control_bar
        )

        return main_layout

    # ==============================================
    # Connect
    # ==============================================

    def connect(self, button=None):

        if self.client.connected:
            return

        name = self.server_name.text.strip()

        if not name:

            self.status.text = (
                "Enter server name"
            )

            self.server_name.focus = True

            return

        self.connect_button.disabled = True

        self.status.text = (
            "Searching..."
        )

        self.status.color = (
            1,
            1,
            1,
            1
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

            Clock.schedule_once(
                lambda dt:
                self.connection_result(
                    success,
                    message
                )
            )

        except Exception as error:

            Clock.schedule_once(
                lambda dt:
                self.connection_result(
                    False,
                    str(error)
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
                "CONNECTED\n" +
                str(message)
            )

            self.status.color = (
                0.2,
                1,
                0.2,
                1
            )

            self.connect_button.disabled = True
            self.disconnect_button.disabled = False

            threading.Thread(
                target=self.receive_screen,
                daemon=True
            ).start()

        else:

            self.status.text = (
                "Connection failed\n" +
                str(message)
            )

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

                if image_size <= 0:
                    break

                if image_size > 50 * 1024 * 1024:

                    print(
                        "Invalid image size:",
                        image_size
                    )

                    break

                data = self.recv_exact(
                    sock,
                    image_size
                )

                if not data:
                    break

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

        except Exception:
            pass

        self.screen_image.texture = None

        self.status.text = (
            "Disconnected"
        )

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

        self.status.text = (
            "Connection lost"
        )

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


if __name__ == "__main__":
    RemoteAndroidApp().run()
