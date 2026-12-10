## Major prompts

- "Read the spec.md and Assign10.md and according to these instructions implement the program"
- "The program currently doesn't have an auth page and sign up/sign in option, please figure out 
what the error is, tell me without modifying the files, given that these are the server errors:
127.0.0.1 - - [09/Dec/2026 21:33:52] "GET / HTTP/1.1" 200 -
127.0.0.1 - - [09/Dec/2026 21:33:52] "GET /studio/style.css HTTP/1.1" 200 -
127.0.0.1 - - [09/Dec/2026 21:33:52] "GET /studio/app.js HTTP/1.1" 200 -
127.0.0.1 - - [09/Dec/2026 21:33:53] "GET /api/v1/health HTTP/1.1" 200 -
127.0.0.1 - - [09/Dec/2026 21:33:53] "GET /api/v1/programs?limit=100 HTTP/1.1" 401 -
127.0.0.1 - - [09/Dec/2026 21:33:53] "GET /api/v1/collections?limit=100 HTTP/1.1" 401 -
127.0.0.1 - - [09/Dec/2026 21:33:53] "GET /favicon.ico HTTP/1.1" 404 -
127.0.0.1 - - [09/Dec/2026 21:35:36] "POST /api/v1/programs HTTP/1.1" 401 -
127.0.0.1 - - [09/Dec/2026 21:35:38] "POST /api/v1/programs HTTP/1.1" 401 -
127.0.0.1 - - [09/Dec/2026 21:35:39] "POST /api/v1/programs HTTP/1.1" 401 -
127.0.0.1 - - [09/Dec/2026 21:36:07] "POST /api/v1/collections HTTP/1.1" 401 -
127.0.0.1 - - [09/Dec/2026 21:36:08] "POST /api/v1/collections HTTP/1.1" 401 -
127.0.0.1 - - [09/Dec/2026 21:36:08] "POST /api/v1/collections HTTP/1.1" 401 -
127.0.0.1 - - [09/Dec/2026 21:36:10] "POST /api/v1/collections HTTP/1.1" 401 -
127.0.0.1 - - [09/Dec/2026 21:36:10] "POST /api/v1/collections HTTP/1.1" 401 -
127.0.0.1 - - [09/Dec/2026 21:36:11] "POST /api/v1/collections HTTP/1.1" 401 -
127.0.0.1 - - [09/Dec/2026 21:36:11] "POST /api/v1/collections HTTP/1.1" 401 -
127.0.0.1 - - [09/Dec/2026 21:36:12] "POST /api/v1/programs HTTP/1.1" 401 -
127.0.0.1 - - [09/Dec/2026 21:36:13] "POST /api/v1/programs HTTP/1.1" 401 -
127.0.0.1 - - [09/Dec/2026 21:36:20] "GET / HTTP/1.1" 304 -
127.0.0.1 - - [09/Dec/2026 21:36:20] "GET /studio/style.css HTTP/1.1" 304 -
127.0.0.1 - - [09/Dec/2026 21:36:20] "GET /studio/app.js HTTP/1.1" 304 -
127.0.0.1 - - [09/Dec/2026 21:36:20] "GET /api/v1/health HTTP/1.1" 200 -
127.0.0.1 - - [09/Dec/2026 21:36:20] "GET /api/v1/programs?limit=100 HTTP/1.1" 401 -
127.0.0.1 - - [09/Dec/2026 21:36:20] "GET /api/v1/collections?limit=100 HTTP/1.1" 401 -"



## Errors fixed

- The initial program doesn't have a frontend sign up/sign in page, although the logic exists in the backend. This is fixed by incorporating a frontend logic.
- When signed in as a user, the page still freeze at the sign up/ sign in page. 