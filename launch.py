"""Start the local server and open the browser once the socket is bound."""
from http.server import ThreadingHTTPServer
from server import Handler
import webbrowser
if __name__=='__main__':
    with ThreadingHTTPServer(('127.0.0.1',8000),Handler) as server:
        print('Krokant: http://127.0.0.1:8000',flush=True)
        webbrowser.open('http://127.0.0.1:8000')
        server.serve_forever()
