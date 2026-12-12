<p align="center"><img src="assets/logo.svg" alt="read-it-never" width="720"></p>

**Your read-later list, audited.**

You have been saving articles for a version of yourself who does not exist. Export your bookmarks, run one command, and face it: oldest bookmark, duplicates, hoarded domains, 3am saves, folders named "misc" and "someday", and your total reading debt in hours, converted into years at 30 minutes a day.

![Example card](examples/read-it-never-card.svg)

## Run it

Export bookmarks from your browser (Chrome: Bookmark Manager, three dots, Export bookmarks. Firefox: Bookmarks, Manage bookmarks, Import and Backup, Export. Edge and Safari export the same format.)

```bash
git clone https://github.com/muditgauniyaal/read-it-never
cd read-it-never
python3 read_it_never.py bookmarks.html
python3 read_it_never.py --demo   # fictional guilt archive
```

Or install it:

```bash
pipx install git+https://github.com/muditgauniyaal/read-it-never
read-it-never bookmarks.html --markdown
```

Python 3.10+, zero dependencies.

```text
  📚 READ-IT-NEVER  -  241 bookmarks

  Verdict: Mild hoarding. There is still hope for you.
  Reading debt: 25.8 hours (0.14 years at 30 min a day)

  Oldest: 2018-12-31 (8.0 years) - A blog post from another era
  In read-later-ish folders: 194
  Saved between midnight and 5am: 74
```

Demo data is fictional. Yours will be worse.

## Privacy

Local only. There is no server, no account, no telemetry and no network call in this tool. It does not check whether your links are dead, because that would mean phoning every site you ever bookmarked. Nothing is uploaded, stored, logged or clicked. The only file it ever writes is a card you explicitly ask for with `--card`.

## Tests

```bash
python3 -m unittest discover -s tests
```

## Disclaimer

Provided "as is", without warranty of any kind. This is a small open-source tool for information and entertainment; reading debt is a joke estimate, not a measurement. The author is not responsible for anything that follows from using it: not for decisions you make, conclusions you draw, bookmarks you delete, data you lose, or outcomes of any kind. You use it entirely at your own risk. Some of those bookmarks mattered once. Check before you purge.

## Support

If this was useful or made you laugh, there is a tip jar at [ko-fi.com/muditgauniyaal](https://ko-fi.com/muditgauniyaal).

MIT. Roast responsibly.
