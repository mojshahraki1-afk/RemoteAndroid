
import socket


DISCOVERY_PORT = 5051
REMOTE_PORT = 5050

DISCOVERY_REQUEST = "FAST_REMOTE_DISCOVER"


class RemoteClient:

    def __init__(self):

        self.sock = None
        self.connected = False


    def get_local_ip(self):

        try:

            sock = socket.socket(
                socket.AF_INET,
                socket.SOCK_DGRAM
            )

            sock.connect(
                ("8.8.8.8", 80)
            )

            ip = sock.getsockname()[0]

            sock.close()

            return ip

        except Exception:

            return None


    def find_server(self, server_name):

        local_ip = self.get_local_ip()

        if not local_ip:
            return None


        parts = local_ip.split(".")

        if len(parts) != 4:
            return None


        network = ".".join(parts[:3])

        server_name = server_name.strip().lower()


        for number in range(1, 255):

            ip = f"{network}.{number}"

            sock = None

            try:

                sock = socket.socket(
                    socket.AF_INET,
                    socket.SOCK_STREAM
                )

                sock.settimeout(0.08)

                result = sock.connect_ex(
                    (
                        ip,
                        DISCOVERY_PORT
                    )
                )


                if result == 0:

                    sock.settimeout(1.0)

                    sock.sendall(
                        DISCOVERY_REQUEST.encode(
                            "utf-8"
                        )
                    )


                    response = sock.recv(
                        1024
                    ).decode(
                        "utf-8",
                        errors="ignore"
                    )


                    response_parts = response.split("|")


                    if len(response_parts) >= 3:

                        if response_parts[0] == "FAST_REMOTE":

                            name = response_parts[1]

                            port = int(
                                response_parts[2]
                            )


                            if name.lower() == server_name:

                                sock.close()

                                return (
                                    ip,
                                    port
                                )


            except Exception:

                pass


            finally:

                if sock:

                    try:
                        sock.close()
                    except Exception:
                        pass


        return None


    def connect(self, server_name):

        result = self.find_server(
            server_name
        )


        if not result:

            return (
                False,
                "Server not found."
            )


        ip, port = result


        try:

            self.sock = socket.socket(
                socket.AF_INET,
                socket.SOCK_STREAM
            )


            self.sock.setsockopt(
                socket.IPPROTO_TCP,
                socket.TCP_NODELAY,
                1
            )


            self.sock.settimeout(5)


            self.sock.connect(
                (
                    ip,
                    port
                )
            )


            # Important:
            # The screen stream must not
            # timeout every few seconds.

            self.sock.settimeout(None)


            self.connected = True


            return (
                True,
                f"Connected to {ip}:{port}"
            )


        except Exception as error:

            self.connected = False

            self.sock = None


            return (
                False,
                f"Connection failed: {error}"
            )


    def disconnect(self):

        self.connected = False


        if self.sock:

            try:

                self.sock.shutdown(
                    socket.SHUT_RDWR
                )

            except Exception:

                pass


            try:

                self.sock.close()

            except Exception:

                pass


        self.sock = None

