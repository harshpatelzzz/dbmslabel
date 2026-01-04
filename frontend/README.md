# NeuroSupport Frontend

Next.js frontend for the NeuroSupport mental health platform.

## Setup

1. **Install dependencies:**
   ```bash
   npm install
   ```

2. **Configure environment:**
   Create a `.env.local` file:
   ```
   NEXT_PUBLIC_API_URL=http://localhost:8000
   ```

3. **Run development server:**
   ```bash
   npm run dev
   ```

4. **Build for production:**
   ```bash
   npm run build
   npm start
   ```

## Project Structure

```
frontend/
├── app/              # Next.js App Router
├── components/       # React components
├── store/            # Redux store
├── services/         # API services
└── utils/            # Utility functions
```

