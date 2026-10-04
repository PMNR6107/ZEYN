import socket
import ssl

hostname = "37e40e512e9ec35cb9ec276b31d75680.r2.cloudflarestorage.com"
port = 443

context = ssl.create_default_context()
try:
    with socket.create_connection((hostname, port), timeout=5) as sock:
        with context.wrap_socket(sock, server_hostname=hostname) as ssock:
            print("Connected!")
            print("Version:", ssock.version())
            print("Cipher:", ssock.cipher())
except Exception as e:
    print("SSL Error:", type(e), e)
