# Major Prompts:
- "read spec.md and Assign09.md and complete the tasks specified inside to build an interative web app. If anything becomes ambuiguous midway, stop and ask for instructions."
- "the current make command `make start` fails and freezes, find out why."
- "currently make start incurs the error below, find out why and fix it:Traceback (most recent call last):
  File "/Users/davidfeng/Desktop/Edu/BU/5Se26F/CS413/CS413-2026-Fall/CS413-2026-Fall-DaveF/assigns/09/MySolution/app.py", line 113, in <module>
    make_server(args.host, args.port, app).serve_forever()
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/homebrew/Cellar/python@3.12/3.12.16/Frameworks/Python.framework/Versions/3.12/lib/python3.12/wsgiref/simple_server.py", line 154, in make_server
    server = server_class((host, port), handler_class)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/homebrew/Cellar/python@3.12/3.12.16/Frameworks/Python.framework/Versions/3.12/lib/python3.12/socketserver.py", line 457, in __init__
    self.server_bind()
  File "/opt/homebrew/Cellar/python@3.12/3.12.16/Frameworks/Python.framework/Versions/3.12/lib/python3.12/wsgiref/simple_server.py", line 50, in server_bind
    HTTPServer.server_bind(self)
  File "/opt/homebrew/Cellar/python@3.12/3.12.16/Frameworks/Python.framework/Versions/3.12/lib/python3.12/http/server.py", line 140, in server_bind
    socketserver.TCPServer.server_bind(self)
  File "/opt/homebrew/Cellar/python@3.12/3.12.16/Frameworks/Python.framework/Versions/3.12/lib/python3.12/socketserver.py", line 478, in server_bind
    self.socket.bind(self.server_address)
OSError: [Errno 48] Address already in use
make: *** [start] Error 1"

# Bug Fixes:
- The initial python server fails at `make start`.
- The initial program doesn't have a `make clean`, fixed through adding such command to clean the cache.
- (not a bug), I mistakenly run `make start` before I do `make stop`, which turns out can cause an error since two programs are conflicting. It can also be solved by finding out the PID of the previous server and kill it.
- The initial web app doesn't invoke the server in Assign07, which leads to errors in trying to use the web app to evaluate text inputs. It is now fixed by ensuring that server in Assign07 is invoked when calling `make start`