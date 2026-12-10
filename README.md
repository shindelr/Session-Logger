# Session-Logger
A web application built with React, Flask, and MySQL to crowdsource data\
about surf spots in Newport, OR.

## Local development
Requires Docker and Node.

```sh
./dev.sh
```

Starts the Supabase local stack, then the Flask backend and Vite frontend in one container.
- App: http://localhost:5173
- API: http://localhost:5001
- Supabase Studio: http://localhost:54323

Supabase keeps running after you stop the app. Stop it with `npx supabase stop`.
