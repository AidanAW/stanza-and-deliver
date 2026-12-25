# Stanza and Deliver

A poetry forgery party game for 2 to 8 players, each on their own phone. Everyone sees two lines of a real poem, forges the next two, then tries to spot the real ones and votes for a favourite.

Runs on GitHub Pages with Firebase Realtime Database (the project shared with Sketchy, Down to the Letter and Hoodwink). It doesn't use Claude.

## Rules in short

- Spot the real lines: 3 points. Each player you fool: 2. Each player who picks your lines as their favourite: 2.
- The game moves on when everyone has locked in or time runs out, and unfinished lines go in as they are. The host can add 30 seconds at a time.
- At the end, whoever won the most favourite votes is Poet Laureate. Ties share it.
- Players guess and pick a favourite on the same screen, and nobody can pick their own verse.
- The poet is only named at the reveal.
- Write the real lines from memory (small slips allowed) and you get 3 points, then only pick a favourite.
- With three players the house always adds exactly one fake. Otherwise it tops the round up to five verses, so it adds none once there are four forgeries.
- About a quarter of the poems are by terrible poets, or by great poets on a terrible day.
- Extracts never played come up first, then the ones played longest ago.

The points are in `RULES` at the top of `js/rules.js`.

## Setting up

1. Firebase console, project `sketchy-8f47c`: Realtime Database > Rules. Paste the contents of `firebase-rules.txt` straight after `"rules": {` and publish.
2. GitHub: Settings > Pages > Deploy from a branch > `main`, `/ (root)`.

## Files

| File | What it is |
|---|---|
| `js/rules.js` | Rules and scoring, no Firebase |
| `js/app.js` | Rooms, syncing and screens |
| `tools/poems.txt` | The poem bank: 68 extracts, each with three house fakes. Edit this, then run `python3 tools/build_poems.py` |
| `js/poems.js` | Built from `tools/poems.txt` |
| `dictionary.txt` | Words for the spelling check, from SCOWL (`tools/SCOWL-COPYRIGHT.txt`) plus poetic words and every word in the bank |
| `img/` | The table and the quill (`tools/build_quill.py` draws the quill) |
| `fonts/` | IM Fell English and Alegreya Sans, under the SIL Open Font License |
| `firebase-rules.txt` | Security rules for this game's data |
| `tests/rules.js`, `tests/play.py` | Rules tests, and a 3-phone game against a fake Firebase |

## The poems

All were published before 1929. The extracts were checked against Project Gutenberg texts, and Wikisource for McGonagall. A few spellings are modernised.

## Data

Everything lives under `stanza/`. `rooms` holds live games: anyone signed in who knows the code can read one, answers included. `played` records when each extract last came up, across all rooms. `answers` logs each round's verses with how many people they fooled and charmed, without names. `notes` holds playtest notes. Those last three are publicly readable.

## Time limits

The host sets them in the lobby (default 2 minutes to write, 1½ to vote, or no limit), and they stay on that phone for next time. The countdown is pinned to the top right on every phone. The game moves on when everyone has locked in or time runs out.

## Scores and prizes

`js/summary.js` draws the scoreboard (each point coloured by where it came from) and the prizes. Duperonomy, Stanza and Deliver and Hoodwinked each keep a copy of the same file, so copy any change across. The prizes and their names are in `js/app.js` (HONOURS and SHAMES), and the pictures in `js/art.js`.
