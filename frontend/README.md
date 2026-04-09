# IVR Platform Frontend

A Next.js frontend for the IVR (Interactive Voice Response) Agent-as-a-Service Platform.

## Features

- **Dashboard**: Create flows from prompts, upload SOW documents, view recent flows
- **Flows Management**: List all flows with status, quality scores, and versioning
- **Flow Details**: View flow configuration, run simulations, deploy to production
- **Real-time Updates**: Auto-refresh flow status during generation

## Tech Stack

- Next.js 16 with App Router
- TypeScript
- Tailwind CSS
- shadcn/ui components
- Sonner (toast notifications)

## Getting Started

### 1. Install Dependencies

```bash
cd ivr-platform/frontend
npm install
```

### 2. Configure Environment

Copy the example environment file:

```bash
cp .env.local.example .env.local
```

Edit `.env.local` to match your backend:

```
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

### 3. Run Development Server

```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

### 4. Build for Production

```bash
npm run build
npm start
```

## Project Structure

```
ivr-platform/frontend/
├── app/
│   ├── flows/
│   │   ├── [id]/         # Flow detail page (simulate, deploy)
│   │   ├── new/           # Create new flow page
│   │   └── page.tsx       # Flows list page
│   ├── upload/            # Upload SOW page
│   ├── layout.tsx         # Root layout with navigation
│   ├── nav.tsx            # Navigation component
│   ├── page.tsx           # Dashboard/home page
│   └── globals.css        # Global styles
├── components/
│   └── ui/                # shadcn/ui components
├── lib/
│   ├── api.ts             # API client for backend
│   └── utils.ts           # Utility functions
├── public/                # Static assets
├── .env.local.example     # Environment variables template
└── package.json
```

## Backend Integration

The frontend expects a backend running at `NEXT_PUBLIC_API_URL` with these endpoints:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/flows/generate` | POST | Create new flow |
| `/flows/{id}` | GET | Get flow details |
| `/flows/{id}/simulate` | POST | Run simulation |
| `/flows/{id}/deploy` | POST | Deploy flow |
| `/sow/upload` | POST | Upload SOW document |

## Development

### Adding shadcn Components

```bash
npx shadcn add <component-name>
```

### Code Style

- TypeScript strict mode enabled
- ESLint configured
- Tailwind CSS for styling

## Troubleshooting

### CORS Issues

Ensure the backend has CORS configured to allow the frontend origin:

```python
# Backend (FastAPI)
allow_origins = ["http://localhost:3000"]
```

### API Connection

Check the backend status indicator in the navigation bar. If it shows red:
1. Verify backend is running at the configured URL
2. Check `NEXT_PUBLIC_API_URL` in `.env.local`
3. Ensure no firewall blocking requests
