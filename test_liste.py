import json
import unittest

import liste

BUGUN = "2026-12-22"
A = "https://a.example"
B = "https://b.example"


def sitemap(*urls):
    return "<urlset>" + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>"


def yazi_a(baslik, zaman):
    return f'<h1 class="x">{baslik}</h1><script>{{"datePublished":"{zaman}"}}</script>'


def yazi_b(baslik, gun):
    return f'<h1>{baslik}</h1><p class="meta__published">Yayın <time datetime="{gun}">x</time></p>'


class Web:
    """Pages by address; an address that is not here fails like an unreachable server."""

    def __init__(self, sayfalar):
        self.sayfalar, self.istenen = dict(sayfalar), []

    def __call__(self, url):
        self.istenen.append(url)
        if url not in self.sayfalar:
            raise OSError("unreachable")
        return self.sayfalar[url]


def basliklar(durum, site):
    return [y["t"] for y in durum[site]["bugun"]]


class Guncelle(unittest.TestCase):
    def setUp(self):
        self.web = Web({
            A + "/sitemap.xml": sitemap(A + "/", A + "/bir/", A + "/dun/", A + "/iki/"),
            A + "/": "<h1>Ana sayfa</h1>",
            A + "/bir/": yazi_a("Bir &amp; <b>Yarım</b>", "2026-12-22T09:00:00+03:00"),
            A + "/iki/": yazi_a("İki", "2026-12-22T11:00:00+03:00"),
            A + "/dun/": yazi_a("Dün", "2026-12-21T23:50:00+03:00"),
            B + "/sitemap.xml": sitemap(B + "/yazi/uc/"),
            B + "/yazi/uc/": yazi_b("Üç", "2026-12-22"),
        })
        self.siteler = {"a": A, "b": B}

    def kos(self, durum=None, bugun=BUGUN):
        return liste.guncelle(durum or {}, self.siteler, bugun, self.web)

    def test_only_todays_titles_newest_first(self):
        d = self.kos()
        self.assertEqual(basliklar(d, "a"), ["İki", "Bir & Yarım"])
        self.assertEqual(basliklar(d, "b"), ["Üç"])

    def test_second_run_reads_only_new_pages_and_puts_them_on_top(self):
        d = self.kos()
        self.web.sayfalar[A + "/sitemap.xml"] = sitemap(A + "/", A + "/bir/", A + "/dun/", A + "/iki/", A + "/yeni/")
        self.web.sayfalar[A + "/yeni/"] = yazi_a("Yeni", "2026-12-22T12:00:00+03:00")
        self.web.istenen.clear()
        d = self.kos(d)
        self.assertEqual(self.web.istenen, [A + "/sitemap.xml", A + "/yeni/", B + "/sitemap.xml"])
        self.assertEqual(basliklar(d, "a"), ["Yeni", "İki", "Bir & Yarım"])

    def test_next_day_starts_empty(self):
        d = self.kos(self.kos(), bugun="2026-12-23")
        self.assertEqual((d["gun"], basliklar(d, "a"), basliklar(d, "b")), ("2026-12-23", [], []))

    def test_unreachable_site_keeps_its_list_and_the_other_goes_on(self):
        d = self.kos()
        del self.web.sayfalar[A + "/sitemap.xml"]
        self.web.sayfalar[B + "/sitemap.xml"] = sitemap(B + "/yazi/uc/", B + "/yazi/dort/")
        self.web.sayfalar[B + "/yazi/dort/"] = yazi_b("Dört", BUGUN)
        d = self.kos(d)
        self.assertEqual(basliklar(d, "a"), ["İki", "Bir & Yarım"])
        self.assertEqual(basliklar(d, "b"), ["Dört", "Üç"])

    def test_empty_sitemap_counts_as_unreachable(self):
        d = self.kos()
        self.web.sayfalar[A + "/sitemap.xml"] = "<html>bakım</html>"
        self.assertEqual(basliklar(self.kos(d), "a"), ["İki", "Bir & Yarım"])

    def test_page_that_failed_is_tried_again(self):
        sayfa = self.web.sayfalar.pop(A + "/iki/")
        d = self.kos()
        self.assertEqual(basliklar(d, "a"), ["Bir & Yarım"])
        self.web.sayfalar[A + "/iki/"] = sayfa
        self.assertEqual(basliklar(self.kos(d), "a"), ["İki", "Bir & Yarım"])

    def test_maintenance_page_is_not_taken_for_the_post(self):
        sayfa = self.web.sayfalar[A + "/iki/"]
        self.web.sayfalar[A + "/iki/"] = "<html><p>Bakımdayız</p></html>"
        d = self.kos()
        self.web.sayfalar[A + "/iki/"] = sayfa
        self.assertEqual(basliklar(self.kos(d), "a"), ["İki", "Bir & Yarım"])

    def test_cut_off_sitemap_changes_nothing(self):
        d = self.kos()
        self.web.sayfalar[A + "/sitemap.xml"] = f"<urlset><url><loc>{A}/bir/</loc></url><url><loc>{A}/ik"
        self.assertEqual(json.dumps(self.kos(d)), json.dumps(d))

    def test_day_is_the_day_in_istanbul(self):
        self.web.sayfalar[A + "/iki/"] = yazi_a("Gece yarısından sonra", "2026-12-21T22:30:00Z")
        self.web.sayfalar[A + "/bir/"] = yazi_a("Yarın", "2026-12-22T21:30:00+00:00")
        self.assertEqual(basliklar(self.kos(), "a"), ["Gece yarısından sonra"])

    def test_removed_page_leaves_the_list(self):
        d = self.kos()
        self.web.sayfalar[A + "/sitemap.xml"] = sitemap(A + "/", A + "/bir/")
        self.assertEqual(basliklar(self.kos(d), "a"), ["Bir & Yarım"])

    def test_nothing_new_leaves_the_state_as_it_was(self):
        d = self.kos()
        self.assertEqual(json.dumps(self.kos(json.loads(json.dumps(d)))), json.dumps(d))

    def test_neither_state_nor_page_names_the_sites(self):
        d = self.kos()
        for cikti in (json.dumps(d), liste.sayfa(d)):
            self.assertNotIn("example", cikti)
            self.assertNotIn("http://", cikti)
            self.assertNotIn("https://", cikti)


class Sayfa(unittest.TestCase):
    def test_titles_are_escaped_under_their_own_heading(self):
        d = {"gun": BUGUN, "a": {"bugun": [{"t": "1 < 2 & 3"}]}, "b": {"bugun": []}}
        h = liste.sayfa(d)
        self.assertIn("22 Aralık 2026 Salı", h)
        self.assertIn("<li>1 &lt; 2 &amp; 3</li>", h)
        self.assertLess(h.index("Bi-Ha"), h.index("1 &lt; 2"))
        self.assertLess(h.index("1 &lt; 2"), h.index("Bi-Bu"))
        self.assertIn("Bugün henüz içerik yok", h[h.index("Bi-Bu"):])
        self.assertIn('name="robots" content="noindex', h)


if __name__ == "__main__":
    unittest.main()
