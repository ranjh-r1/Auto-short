# Auto Short Bot

Roz ek YouTube Short, bina PC ke, free tools se.

Flow: category rotation (+ India trends) -> Gemini script (Hindi voice text + Hinglish captions + video keywords)
-> Pixabay real vertical stock video -> gTTS Hindi awaaz -> 3-3 shabdon ke bade captions -> (optional) music
-> YouTube upload. GitHub Actions roz 9 AM IST pe chalata hai.

## GitHub Secrets (Settings > Secrets and variables > Actions)
`GEMINI_API_KEY`, `PIXABAY_API_KEY`, `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`
(YT wale 3 pehle wale hi rahenge. Pexels ya Cloudflare secrets ab nahi chahiye.)

## Files replace karo
Purani repo me is zip ki saari files upload karke replace karo. `.github` folder na dikhe to
`WORKFLOW_daily.yml` ka content `.github/workflows/daily.yml` me paste karo.

## Music (optional)
`assets/music/` me royalty-free .mp3 (YouTube Audio Library se) daalo. Bot random ek lagayega.

## config.json
`categories` (roz agli category), `scenes`, `privacy` ("private" se shuru, phir "public"), `model`.

## Zaroori
- Sirf AI-bani videos ko YouTube "mass-produced" maan sakta hai. Channel ka naam, logo, ek fixed style aur
  apna kuch touch rakho.
- Studio me upload ke baad "Altered content" (AI-generated) option check karo.
- Trends fetch fail ho jaye to bot khud general fact pe chala jata hai.
