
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

from remote_client import RemoteClient


class RemoteAndroidApp(App):

    def build(self):

        self.client = RemoteClient()

        self.screen_image = None
        self.connect_button = None
        self.disconnect_button = None
        self.status = None

        main_layout = BoxLayout(
            orientation="vertical"
        )


        # ==========================================
        # Control bar
        # ==========================================

        control_bar = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=60,
            spacing=5,
            padding=5
        )


        self.server_name = TextInput(
            text="MojPC",
            multiline=False,
            font_size=18,
            size_hint_x=0.30
        )

        control_bar.add_widget(
            self.server_name
        )


        self.connect_button = Button(
            text="Connect",
            font_size=18,
            size_hint_x=0.18
        )

        self.connect_button.bind(
            on_release=self.connect
        )

        control_bar.add_widget(
            self.connect_button
        )


        self.disconnect_button = Button(
            text="Disconnect",
            font_size=18,
            size_hint_x=0.18,
            disabled=True
        )

        self.disconnect_button.bind(
            on_release=self.disconnect
        )

        control_bar.add_widget(
            self.disconnect_button
        )


        self.status = Label(
            text="Ready",
            font_size=16,
            size_hint_x=0.34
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


        return main_layout


    # ==============================================
    # Connect button
    # ==============================================

    def connect(self, button):

        if self.client.connected:

            return


        name = self.server_name.text.strip()


        if not name:

            self.status.text = (
                "Enter server name"
            )

            return


        self.connect_button.disabled = True

        self.status.text = (
            f"Searching for {name}..."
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


    # ==============================================
    # Connection result
    # ==============================================

    def connection_result(
        self,
        success,
        message
    ):

        self.connect_button.disabled = False


        if success:

            self.status.text = (
                "CONNECTED\n"
                + message
            )


            self.status.color = (
                0.2,
                1,
                0.2,
                1
            )


            self.disconnect_button.disabled = False


            # Start receiving the screen.

            threading.Thread(
                target=self.receive_screen,
                daemon=True
            ).start()


        else:

            self.status.text = message


            self.status.color = (
                1,
                0.2,
                0.2,
                1
            )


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
                # Receive JPEG data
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

            chunk = sock.recv(
                size - len(data)
            )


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
    # Disconnect button
    # ==============================================

    def disconnect(self, button=None):

        self.client.disconnect()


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

        self.client.disconnect()


if __name__ == "__main__":

    RemoteAndroidApp().run()

