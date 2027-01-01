# Ενεργοποίηση πάνελ /admin — βήματα μετά τον λογαριασμό GitHub
1. Δημήτρης: δημιουργία λογαριασμού https://github.com/signup (email jamesmand@gmail.com) — μόνο αυτό χρειάζεται από τον ίδιο για αρχή.
2. Muse: gh auth login (device code, ο Δημήτρης πατάει επιβεβαίωση), δημιουργία private repo oktonia-site, push του παρόντος repo, συμπλήρωση repo στο site/admin/config.yml.
3. GitHub OAuth App (Settings > Developer settings): callback https://auth.oktonia.org/callback· secrets στο Worker: wrangler secret put GITHUB_CLIENT_ID/SECRET, deploy auth-worker/.
4. Cloudflare Pages project oktonia: σύνδεση με GitHub repo (ένα κλικ έγκρισης GitHub App), build command `python3 tools/build.py`, output `site`. Μέχρι τότε το live μένει με wrangler deploy όπως τώρα.
5. Δοκιμή: login στο oktonia.org/admin με GitHub, test ανακοίνωση στα Νέα, δημοσίευση, έλεγχος live, διαγραφή test.
