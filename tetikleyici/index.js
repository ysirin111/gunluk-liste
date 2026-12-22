// Starts the list workflow every 10 minutes: GitHub's own schedule runs hours late on this account.
const URL = 'https://api.github.com/repos/ysirin111/gunluk-liste/actions/workflows/guncelle.yml/dispatches';

export default {
  async scheduled(event, env) {
    const res = await fetch(URL, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${env.GITHUB_ANAHTARI}`,
        Accept: 'application/vnd.github+json',
        'User-Agent': 'gunluk-liste-tetikleyici',
      },
      body: JSON.stringify({ ref: 'main' }),
    });
    if (!res.ok) throw new Error(`GitHub ${res.status}`);
  },
};
