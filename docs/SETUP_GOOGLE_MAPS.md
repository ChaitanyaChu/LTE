# Google Maps API Setup

## Secure Setup (API Key Protected)

Your API key is kept **secure on the backend** - it's never exposed in frontend code.

### How It Works

1. **Frontend** (your website) → calls backend endpoint
2. **Backend** (backend.py) → uses API key to call Google Maps
3. **Google Maps** → returns validated address
4. **Backend** → returns result to frontend
5. API key stays **completely hidden** ✅

### Setup Instructions

#### 1. Create Your `.env` File (Secure!)

Create a file called `.env` in your project root:

```bash
cd "/Users/chay/Desktop/Light Touch Errands"
cp .env.example .env
```

#### 2. Add Your Google Maps API Key to `.env`

Open the `.env` file and replace with your actual key:

```
GOOGLE_MAPS_API_KEY=AIzaSyDxxxxxxxxxxxxxxxxxx
```

Replace `AIzaSyDxxxxxxxxxxxxxxxxxx` with your real key from Google Cloud Console.

#### 3. Run the Backend Server

```bash
python3 backend.py
```

You should see:
```
🔐 Address validation server running on port 8001
```

#### 4. In Another Terminal, Run the Frontend Server

```bash
python3 -m http.server 8000 --directory "/Users/chay/Desktop/Light Touch Errands"
```

#### 5. Test the Integration

Open http://localhost:8000/#booking

Try entering an address like:
- `1821 Plymouth Dr, Princeton, TX`
- `Main Street, Princeton, TX`
- `North Front Street, Princeton, TX`

The frontend will validate through your secure backend.

### Production Deployment

When going live:
1. Create `.env` file on your server
2. Add your `GOOGLE_MAPS_API_KEY` to the `.env` file
3. Run `backend.py` on port 8001 (or any port)
4. Update frontend to point to your server URL instead of localhost:8001
5. Make sure `.env` is in `.gitignore` (already set up!) ✅
6. API key stays secure on your backend ✅

---

## Security Checklist ✅

- [x] API key NOT in frontend code
- [x] API key NOT in git repository
- [x] Backend validates addresses
- [x] CORS enabled (works cross-domain)
- [x] House-level verification via Google Maps
- [x] Addresses must be in Princeton, TX area

## Support

If validation fails:
1. Check API key is set correctly
2. Check backend is running on port 8001
3. Check address format (e.g., "1821 Plymouth Dr, Princeton, TX")
4. Check Google Cloud Console for API key restrictions
