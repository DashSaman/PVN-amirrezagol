"""Isolated browser control plane. No public socket, browser launch or login logging."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'Setup'),str(root/'vendor')]
import linux_support as linux
import server, engine, secrets, threading, time

class Bounded(server.Local):
    slots=threading.BoundedSemaphore(16)
    def process_request(self,request,address):
        if not self.slots.acquire(False):
            self.shutdown_request(request)
            return
        try: super().process_request(request,address)
        except BaseException:
            self.slots.release()
            raise
    def process_request_thread(self,request,address):
        try: super().process_request_thread(request,address)
        finally: self.slots.release()

def main():
    linux.credential()
    engine.verify_binary(payload=False)
    wizard=server.Wizard()
    with Bounded(('127.0.0.1',server.PORT),server.Handler) as http:
        http.timeout=2
        http.wizard=wizard
        import bot
        bot.start(wizard.hubs,server.LOCK)
        while True:
            http.handle_request()
            if server.LOCK.acquire(False):
                try:
                    wizard.expire()
                    if server.EXPIRES and time.monotonic()>=server.EXPIRES:
                        server.SESSION=secrets.token_urlsafe(32)
                        server.EXPIRES=0
                        wizard.reset()
                finally: server.LOCK.release()

if __name__=='__main__': main()
