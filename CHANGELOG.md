# Changelog

## 0.16.0

- **Pick the music by continent or region.** The country menu (and 📻 Radio) now also takes the Americas, with North America, Central America, the Caribbean and South America; Europe, with its north, west, south and east; Asia, with East, Southeast, South, Central and the Middle East; Africa and Oceania. With or without a style: *Folk metal · Northern Europe*.
- It's as strict as a country: only artists from there. Each record keeps its own flag, the countries take turns so one doesn't fill the deck, and the pixel DJ travels to the country of the song that's playing.
- The search box finds them by other names too ("sudamerica", "nordic", "balkans").
- Credits: an idea by **Marrón**, tester and source of ideas.
- Performance: nothing extra on screen; a new region searches up to 54 artists in the background, three at a time, and is kept for two weeks.

## 0.15.10

- **Anthems no longer stay behind in the queue.** With 🏟️ Epic on, the Auto-DJ queues an anthem right away; turning Epic off (or changing the radio's style) left it there, and it played later in the middle of a folk metal or hip hop radio. Now the Auto-DJ's own songs leave the queue when the filters they were picked with change.
- During a radio, an anthem of another style that nobody asked for in IsmaVibe (left from before a restart, or queued by another IsmaVibe on the same Sonos) also leaves the queue. The songs people pick in IsmaVibe are never touched, also after a restart. The console says what left.
- **Auto-DJ starts in ∞ Always.** It used to go back to "at end of queue" every time IsmaVibe started.
- Performance: nothing on screen; one look at the queue every 15 seconds while music plays.

## 0.15.9

- **A new radio starts with a clean queue.** Songs queued before it (another radio's, the anthems, an old queue) could still play in the middle of it. Now they leave the queue when the radio starts.
- **The first song always starts the radio.** Whatever you choose for the first record (even "after this one"), it plays right away. Pressing ▶ while the radio waits plays its first record, not the old song left on pause.
- The console says when a song playing during a radio wasn't picked by IsmaVibe (it was already in the Sonos queue, or came from another app).
- Well-known artists keep their own style: Queen is classic rock, not heavy metal. Each artist's style is looked up again once after this update.
- Performance: nothing on screen; one clean-up of the queue per new radio.

## 0.15.8

- **📻 Radio takes the lead.** The button is now first on the left of the bar, bigger and always full of the theme's colour, with the style in large and where it's from under it ("Black metal / 🇳🇴 Norway"). While a radio is playing, a red "on the air" light beats on it. On phones it has a row of its own.
- All / Keep / Raise / Lower moved to the right, where the Radio button was.
- **A countdown when a music database doesn't answer.** "⏳ Trying again in 12 s", with a bar and which one isn't answering. It now really retries by itself (after 15, 30, 60 and 120 s); before, it could stay on "Trying again in a few seconds…". If one database answers that there's nothing, it says so right away instead of waiting for the other.
- While it looks for the artists, the notice counts the seconds.
- The console's DJ has a few new moods.
- Phones sideways: a record no longer sits on top of the middle one.
- Performance: almost nothing. The light is one tiny animation that only runs while a radio plays, and stays still in the light mode for weak TVs.

## 0.15.7

- **📻 Radio, rebuilt so it works with every style.** "Metal", "Rock", "Pop" and the other broad styles threw away every band with a more precise style (Mayhem is black metal, not "metal"), leaving a handful of obscure ones. Now a radio of all metal takes every kind of metal.
- **Songs in seconds, not at the end.** The records appear while the search goes on; before, nothing showed until every artist had been searched and measured.
- **Always something to start from.** IsmaVibe now knows well-known artists of each of its ~100 styles, with their country, and starts from them; Wikidata then adds more, and MusicBrainz when Wikidata brings few or doesn't answer.
- A failed or empty search is no longer kept for two weeks: it's tried again in seconds or minutes.
- **Messages that make sense.** The notice says what it's looking for and where ("Black metal · 🌎 the whole world", with progress); "nothing" only when it really searched, and a different message when the databases aren't answering.
- A country + style radio searches that exact style there, and each record on the deck is a different artist.
- Performance: none on screen; up to 48 catalog searches per new radio, three at a time, in the background.

## 0.15.6

- **📻 New radio, all in one place.** The country menu, the style menu and "From zero" are now one button in the filter bar, showing what's on (🇨🇴 Colombia · Rap en español) or "Radio". It opens a panel with the country (or 🌎 the whole world) and the style, both with the search box, and "▶ Start radio": every other filter goes off, the music pauses, the middle record says "Pick a track to start this radio: Rap en español · 🇨🇴 Colombia", and the deck shows only that — a country's artists in that style, or the world's best known of that style. Tap a song and the radio starts from it; Auto-DJ keeps to that country and style. "Follow the playing song" in the same panel clears them without pausing.
- **The narrator's button is now 🎙 LOCUTOR (HOST in English)**, with a microphone, back on its own without the style menu under it; **📻 Radio** is the new button that starts a radio. Two different things, two different names.
- **Auto-DJ never plays another style.** After Arkona (folk metal) it could pick pure folk (Gontzal Mendibil): a song whose style wasn't known yet could be picked, and with "All" another style was a last resort. Now a song of unknown style is looked up before it's picked and only plays if it fits, and another style never plays; the world's songs of the style fill in when the radio runs short.
- **The world of the style, always and from many countries.** The world's songs of the playing style no longer wait for the radio to run short: a third of the records on the deck go to them, and every third Auto-DJ pick is one of them. The world search now takes the best-known artists of each country in turn (Finland, Germany, Spain, India, Russia…) instead of twenty from the country with the most famous bands, and shows their flag.
- Performance: none on screen; starting a radio starts that search once (kept two weeks).

## 0.15.5

- **The whole world of a style, not only the song's radio.** Without a country picked, the suggestions came only from the playing song's radio (a few dozen songs), so a rare style could look like it had two songs in the world. Now, when the radio has few songs of the playing style, IsmaVibe also asks Wikidata for the world's best-known artists of that style and its close styles (folk metal: also viking, pagan, symphonic, gothic metal) and adds their songs to the deck and to Auto-DJ, closest to the playing song first. Found in the background, kept two weeks; an artist whose real style is another one is left out.
- **A clear message when the filters leave nothing.** "Nothing that way for this song" now says which choice leaves it empty (e.g. «Keep» · style Symphonic deathcore) and one tap (or OK on the remote) shows them all again.
- **↺ From zero.** A button next to the country menu appears whenever a filter is on; one press clears them all (direction, tone, anthems, country and style) and the deck starts over. Then pick, for example, a country and "Rap en español" and you get that style from that country.
- Picking a style in the 🎸 menu puts the direction filter back on "All" ("keep the energy" of the playing song doesn't apply to another style).
- Performance: none on screen. One Wikidata query and a few catalog searches per style, once every two weeks, in the background.

## 0.15.4

- **The deck no longer stays empty for a whole song.** With the playing song's style known, the records of its own radio whose style was still being looked up weren't shown; when the style sources were slow or resting (MusicBrainz "resting after 503"), that could last the whole song ("Looking for records with the same vibe…" over Arkona with Finland (10) in the radio). Now those radio songs show after the known fits while their style is looked up, and the lookups are retried every 45 s instead of once. A country's explored list stays strict (only known fits).
- **The country and style menus open the searchable list on Android TV too.** The remote's OK opened the system list (without search); both menus are now buttons that open IsmaVibe's list.
- **Hip hop / Rap.** The family is now called "Hip hop / Rap", and it has more styles: Spanish-language rap, gangsta rap, grime, boom bap (conscious, old school, underground…), trap (cloud, emo rap), drill. Artists are looked up once more.
- Performance: none on screen.

## 0.15.3 — Minor adjustments

- Phones sideways and small tablets (touch screens only; the TV keeps its look): the controls on the right of the player (RADIO, style menu, volume) slid over the play buttons and the Camelot key. On those widths the RADIO label, the speaker icon and some gaps now give way (📻 ON / OFF, like on phones), so everything fits side by side.
- Performance: none.

## 0.15.2 — Minor adjustments

- **Search box in the country and style menus.** Both now open a list with a search box on top: type a few letters ("jap", "bossa") and only the matches stay, accents and capitals don't matter; a country's code works too ("jp", "co"). With a TV remote the list opens on the current choice (the on-screen keyboard only if you move up to the search box); with a mouse or a phone, straight to typing. Back or Escape closes it.
- Performance: none.

## 0.15.1 — Minor adjustments

- New styles: **bossa nova, MPB, samba (pagode, choro), axé, forró, sertanejo, funk carioca, flamenco and fado**, in the 🎸 menu and in the artists' styles. Bossa nova was filed under jazz and samba wasn't known at all. Bossa nova sits next to MPB, samba and jazz; forró next to sertanejo; funk carioca next to trap and reggaeton.
- The country search for these styles also finds them on Wikidata (Brazil + samba, Spain + flamenco…).
- Artists are looked up once more with the new styles.
- Performance: none.

## 0.15.0

- **Style menu.** Under the RADIO button (now a bit shorter) there's a 🎸 menu with every style IsmaVibe knows, grouped by family (folk metal, nu metal, heavy metal, Asian pop, salsa…). Pick one and the deck and Auto-DJ follow that style instead of the playing song's. **With a country picked too, you get that style from that country** (e.g. Japan + Asian pop, Bolivia + heavy metal). "🎸 Style" goes back to the playing song's own style. The choice is kept and shared by every screen.
- Without a country, the style is looked for in the playing song's radio; if it has none, the deck suggests picking a country to search there.
- Includes 0.14.16: the QR code to set the Gemini key from a phone.
- Performance: none on screen; choosing a style with a country starts that country's search for it (once, kept two weeks).

## 0.14.16 — Minor adjustments

- **The Gemini key from your phone, no typing on the TV.** The "🤖 Gemini" section shows a QR code on big screens: scan it with a phone on the same Wi-Fi, the same section opens there (highlighted, with the cursor in the key field), paste the key and tap Save. It's saved on the TV.
- Performance: none (the QR is drawn only when the settings are open).

## 0.14.15 — Minor adjustments

- **Gemini has its own section in the settings.** The key was inside the narrator's options, so it looked like it was only for the narrator (and on some screens it couldn't be set). Now "🤖 Gemini (optional)" is a section of its own, with a note: the key settles an artist's style when the sources disagree (with the song's title as a clue) and, if chosen, writes the narrator's lines.
- Performance: none.

## 0.14.14 — Minor adjustments

- **Only the exact name counts.** MusicBrainz also brought artists whose name is *part* of the one playing: Zhou Xun (Chinese actress and singer) took the styles of a band called "Xun" (technical death metal). Names must now match exactly.
- **The first sentence of the artist's article decides,** and words that only describe the surroundings no longer count: "…a Chinese metalcore band active in Beijing's rock scene" is metalcore, not rock. Words that also mean other things in prose (slam, drill, trap, house, swing…) are only read from genre lists, not from articles. MusicBrainz tags weigh a bit less.
- **The song's own tag can overrule a style that rests on one source only,** not only for namesakes.
- Asian pop (Mandopop, Cantopop, C-pop, J-pop) is now recognised.
- Artists are looked up once more with these rules.
- Performance: none on screen.

## 0.14.13 — Minor adjustments

- The country search says clearly what it's doing: "Looking for this country's music in this style…" (blinking) while it explores, "Checking the style of this country's songs…" (blinking) while their styles are looked up, and "I searched this country: nothing in this style. Try another country or clear the filter." when it's done.
- The notice at the end of a country search counts what the deck really shows: "Fiji: 6 songs ready" no longer appears over an empty deck; it says how many are in this style, or that none are (or that their style is being checked).
- When the picked country has nothing left in this style, the music goes on, and the deck says it clearly: "🌎 Nothing more from 🇫🇯 Fiji in this style. To keep the music going, Auto-DJ changed country: song – artist (🇺🇸 United States)".
- A namesake of another kind of music no longer wins: when the playing song can't be identified by its recording, its own genre tag is now always checked, and if it's a wholly different kind of music (pop vs death metal) the song's tag wins for that song.
- The first line of the artist's Wikipedia article ("…is a Chinese metalcore band") now weighs more than the long genre lists of Wikidata: Yaksa is metalcore, not death metal. Artists are looked up once more.
- Performance: one Deezer request per song that can't be identified (cached).

## 0.14.12

- **Two artists with the same name are told apart.** The playing song's real artist is now identified on MusicBrainz by the recording itself (its ISRC, or title + artist), and that exact artist's styles and country are looked up by its id (Wikidata entry, its own Wikipedia article, its MusicBrainz tags; Gemini with the song's title when they disagree). "Private Jet" is by Antonio Romano the electronic producer, not by the Argentine thrash guitarist of the same name.
- When the recording can't be found, and the song's own tag is a wholly different kind of music from the name's styles (electronic vs thrash), the song's tag wins for that song.
- **No Sonos on this Wi-Fi? The mode switch is always there.** In Sonos Mode with no speaker found, the menu at the top stayed empty, so there was no way to switch to YouTube Music, TIDAL or Pear. Now the menu always lists the other modes, and the yellow notice says "No Sonos on this Wi-Fi · tap to switch mode" and opens the mode chooser.
- **The country filter is strict.** With a country picked, the deck only shows that country's songs of the playing song's style (or close). It no longer fills the empty places with the same style from other countries: fewer records, or the "looking" message while the country's music is being explored, instead of the wrong country.
- **Auto-DJ follows the country too.** With a country picked, Auto-DJ only chooses that country's songs of the playing style (or close), even when a song from elsewhere fits the BPM better. Only when the country has nothing left in that style does the music go on with the same style from elsewhere, and the console says so.
- Performance: one more MusicBrainz request per song that plays (cached), plus a lookup of the exact artist only when it differs from the name's.

## 0.14.11 — Minor adjustments

- The ♥ next to the playing song now also shows for songs playing on the speaker without a catalog match ("manual matching"): when you save one, IsmaVibe finds it in the catalog so it can be played again from Favorites. If it can't be found, it says so.
- The artist's country no longer comes from something else with the same name: Satyricon showed 🇮🇹 because of Fellini's film "Satyricon". Only musicians and bands (those with a MusicBrainz id on Wikidata) count now, so Satyricon is 🇳🇴 again. Artists are looked up once more.
- Performance: none; one catalog search only when you tap ♥ on such a song.

## 0.14.10

- **Exact styles, not broad families.** The genre module was rebuilt around ~90 real styles (symphonic deathcore, deathcore, metalcore, death metal, pop punk, hardcore punk, post-hardcore, rock en español, salsa, latin pop, Christian music…), each in a cluster of close styles. "Keep" only follows the same style, its cluster or a neighbour cluster: Lorna Shore → Whitechapel, Masacre, Bring Me The Horizon yes; Kraken's heavy metal, Shakira or Alex Campos never.
- **Why it failed before:** "deathcore", "metalcore" and the like weren't recognised at all, so the three sources found nothing and Deezer's song tag ("Rock") won.
- **The artist decides, not one song's tag.** The song's genre line now shows the artist's styles by vote (e.g. DEATHCORE), with the sources in the tooltip; it waits a few seconds for the vote instead of showing a guess.
- **Faster and kinder to the sources:** the deck's artists are asked to Wikidata in one query; MusicBrainz is only asked when Wikidata and Wikipedia don't agree; four artists are looked up at a time.
- Artists looked up by older versions are looked up once more.
- Performance: none on screen. One Wikidata query per deck plus up to four small Wikipedia requests per new artist, once, in the background.

## 0.14.9

- **The style is respected from the first second of each song.** The real cause of KAROL G after Masacre: the suggestions for a song are built in a second, before the song's style is known, and they were kept like that for the whole song, so the style rules had nothing to go on and a country's famous names (any style) filled the screen. Now everything learned later (the song's genre, each artist's style) is applied right away, on the next refresh of the deck and before every Auto-DJ pick.
- **The artist's real style, by vote.** The style of each artist is now decided by several sources that say what the artist *is*, not what one song was filed under: Wikidata's genres for the artist, the first lines of the artist's Wikipedia article (Spanish, then English; "…es una banda colombiana de death metal"), and MusicBrainz tags. With two bands of the same name, the one from the artist's country wins. If they disagree or none knows, and a Gemini key is set, Gemini settles it (with Google Search when the key allows it). Deezer's song genre is only the last resort. The console shows each verdict and its sources (🎸 Masacre: Metal (Wikidata, Wikipedia)). Artists looked up by older versions are looked up once more. The same artist always counts as the same style.
- **With the style known, only that style or a neighbour is shown.** A song whose style isn't known yet waits while it's looked up; another style never shows. With the style still unknown, a country's famous names (any style) aren't used: the song's own radio fills the screen meanwhile.
- Performance: none on screen. Per new artist, once (then cached): one Wikidata query and up to four small Wikipedia requests, in the background; one Gemini question only when the sources disagree.

## 0.14.8 · Minor adjustments

- **No more unknown styles sneaking in with a country picked.** With Slipknot playing and Colombia picked, the Auto-DJ queued a Disney song: that artist's style wasn't known yet, and unknown was allowed. Now, when the playing song's style is known, a country's songs only show and get picked if they are the same style or a neighbour; while a style is still being looked up, the song waits. If the country has nothing in that style, the same style from anywhere comes first (the style comes before the country). Performance: none.
- **An honest vibe score.** The number on each record now also counts the style: a song of another style can't show 88 just because its BPM and key fit (Marilyn Manson → a bachata now shows about half). Performance: none.

## 0.14.7

- **The playing song's style comes first, over every filter.** Whatever is on (a country, Light/Dark, Keep/Raise/Lower), the records on screen and the Auto-DJ's picks go in this order: the same style as the song that's playing, then its neighbours (metal → rock), then songs whose style isn't known yet, and another style only when nothing else is left. If a filter would pick a song of another style while songs of the same style are waiting, the style wins. So Cinderella never jumps to KAROL G. Performance: none (it reorders what's already there).
- **Exploring a country keeps the style.** With a country picked, the records used to be that country's best-known artists, whatever the style: a Colombian metal song brought J Balvin and KAROL G. Now IsmaVibe also looks for that country's artists filed under the playing song's style on Wikidata (rock and metal, salsa, hip hop…), puts the same style first and its neighbours after, and leaves out the jumps (metal → reggaetón). If few are found, that country's songs from the playing song's own radio fill in. Each country + style is found once and kept two weeks. Performance: one Wikidata request and about 24 music-service searches the first time a country meets a new style, plus a few MusicBrainz lookups in the background; nothing after that.

## 0.14.6 · Minor adjustments

- **The Auto-DJ's moods stay on screen long enough to read.** A mood line (and the invitation to join) now stays at least 3 seconds in the console, even when other lines arrive right behind it; before, some were replaced in under a second. Performance: none.

## 0.14.5

- **📡 The console invites others to join.** When nothing new has happened for 25 seconds, the console shows, in light blue, the deck's address on the home network (for example *http://192.168.1.20:8787/*) and invites anyone on the same Wi‑Fi to open it in their browser — Safari on an iPhone too — and run the session from there. Anything new takes the line back at once. Performance: the address is worked out once a minute (no network traffic) and rides on the usual request.

## 0.14.4

- **The Auto-DJ has feelings now.** The console tells how the Auto-DJ takes each song, in pink: it gets up and dances to the fast ones, relaxes with the slow ones, gets thoughtful with songs in a minor key and smiles with the bright ones, winks or smiles when it picks the next song, and with lyrics mode on it sings along when the lyrics are synced. Chosen from the song's tempo, key and vibe. Performance: none.
- **Console: an endless ticker.** A line too long for the screen now scrolls calmly and without stopping, like a news ticker (no more jumping back to the start), until something new happens; new lines show up right away. Performance: one transform animation the GPU runs (nothing is redrawn).

## 0.14.3 · Minor adjustments

- **Console: long lines slide like a marquee.** A line that doesn't fit no longer ends in "…": after a short pause it slides left until its end shows, and while nothing new happens it keeps going round. When many lines arrive together they still pass quickly. Performance: the slide is a transform the GPU moves (nothing is redrawn).
- **Console: where the lyrics come from.** With lyrics mode on, the console says what kind of lyrics a song has (synced line by line, plain text, instrumental or not found), that they come from LRCLIB.net, and whether they were already saved on this device. Performance: none.

## 0.14.2

- **🖥 The console, for the curious.** A line under everything, in green terminal letters, that shows what IsmaVibe is doing under the hood as it happens: the song that starts playing, where each BPM and key come from (Deezer by ISRC, GetSongBPM, or estimated by listening to the 30 s preview), the genre and its sources (Deezer, MusicBrainz), the search for records with the same vibe on TIDAL's radio and how many songs were scored (and the best one), what the Auto-DJ picked and where it put it, the narrator's and the artist card's lookups, the lyrics search, and the engine's own notices and warnings (in yellow). On by default; turn it off per screen in *Settings → Visual effects → Console*. Performance: on the server, each line is a few bytes in a list of the last 200 (tens of KB at most); on the network, the new lines ride on the deck's usual 2-second request (nothing extra when nothing happens); on screen, one line of text updated at most about 3 times a second and a blinking cursor (an opacity animation the GPU handles). Fonts already on the device, nothing to download.
- The empty-queue note is shorter so it fits: *"Queue empty: Auto-DJ picks the next one"*.
- Fix: in 0.14.1, when there was no room for every record, the *Themes* layouts could stop drawing them. Records also shrink a little before any is left out.

## 0.14.1

- **TVs: the whole deck fits on screen, no scrolling.** On most TVs (and other short landscape screens) the header wrapped into two rows and the player fell below the edge. Now the header is one row with slightly smaller buttons (the *Auto-DJ* and *Themes* labels become icons only), the player is more compact and the records take the rest of the height. *Auto-DJ picked…* stays on one line everywhere and is hidden on short screens, where the queue panel still shows it. Performance: none (layout only).
- **Records no longer stack on top of each other.** On short screens with many suggestions, two records could land on the same spot. Now, when they really don't fit, the ones with the lowest vibe are left out (they come back when there's room). Performance: none.
- **"Looking for records with the same vibe…" stands out.** The deck's messages now sit on a dark pill, and while it looks for records the pill fades in and out, so you can still see the deck behind it. Performance: a small opacity animation only while it searches (the GPU handles it with no redraw), none with reduced motion.
- The *Listen here* button no longer shows when there's nothing to listen to (it's only for *Pear on a PC*).

## 0.14.0

- **☀️ Light / 🌑 Dark: only bright or only dark keys.** A strict filter next to Raise and Lower: *Light* lets in only songs in a major key, *Dark* only songs in a minor key. A song whose key isn't known stays out, and the Auto-DJ obeys it: when a song's radio has nothing left in that tone it uses songs that came up earlier, and if there are none it queues nothing. It works on top of Keep / Raise / Lower and Country. The deck's background turns golden or violet, and in DJ mode there's a big sun or a moon. Performance: no extra CPU or GPU to filter; on the network, the radio asked for is longer (5 screens of songs instead of 3), plus two more radios per song when few fit. Songs without a key are estimated from their 30 s preview, 4 at a time and only until the screen is full, once per song (saved): that's the part a weak TV box can notice.
- **🏟️ Epic: only anthems**, the songs everyone sings together. They come from a starter list and from public Deezer playlists (a song gets in when at least two of them have it), ranked by how well they follow what's playing. Combines with Light, Dark and Country, and in DJ mode the crowd raises its arms in front of the stage. Performance: the first time, about 90 searches in the background, a couple of minutes; then saved for two weeks. Nothing is asked until you turn it on.
- When only the BPM of a song is known, its key can now come from listening to the preview (shown with ~).
- **The mood changes right away.** Picking Light, Dark or Epic now changes the very next song: the Auto-DJ's own songs that don't fit leave the queue and one that fits goes right after the song playing. A note on the deck says what's next, with **▶ Now** to cut to it without waiting. Songs that people picked (on the deck or with the party QR) are never removed; the new one only goes ahead of them. If nothing fits yet it keeps looking for 45 s. With the Auto-DJ off it only takes its old songs out. Performance: a few queue reads at the moment of the change, nothing afterwards.
- **🎉 Party mode.** The new QR button (next to ♥) opens the party: a big QR code that guests scan with their phone's camera. They land on a small IsmaVibe page (no app, nothing to install, same Wi‑Fi) that shows what's playing and what comes next, lets them search the catalog or tap one of the DJ's suggestions, and puts their song **at the end of the queue**. The deck shows who asked for what (*"🎉 Ana asked for: …"*). Each guest waits 20 s between requests and can have 3 songs waiting at most, a song already queued can't be asked for twice, and the names come from the catalog, not from the guest's page. Every party gets a new code, so an old photo of the QR stops working; *End the party* closes it. Works in all four modes. Nothing leaves the home network. Performance: none while it's off; on, each guest's phone asks for a small summary every 5 s (only while their page is open) and one catalog search per search typed.
- **IsmaVibe builds its own queue (Sonos).** It no longer inherits the old Sonos queue: when a deck opens after 3 hours without one (or in another room), only the song playing stays and the old songs (before and after it) leave the queue; then the Auto-DJ and what people pick fill the new one. If the speaker is playing and only a few songs (3 or fewer) are coming up, those stay: that's a party already going. If Sonos plays something else (radio, line-in), the whole old queue goes. The queue panel has a **New** button to do it any time (tap twice). IsmaVibe remembers how a TIDAL song looks in the queue (vibedeck-queue.json), so it can add songs to an empty queue. Performance: one request to the speaker when a session starts.
- **Pixel visualizer.** LED bars in pixel squares around the center record, like the old Winamp spectrum: kick on each beat, hi-hats in between and a little cap that falls slowly. IsmaVibe doesn't get the sound itself (it plays on the Sonos or in the music app), so the bars follow the song's BPM and position. It follows the theme's colors. On by default, off on TVs and in lite mode (Settings → Visual effects → Visualizer). Performance: one canvas at 30 frames per second at most, ~250 small squares per frame; it stops when nothing plays, when the screen is hidden and under DJ mode.
- **Google Play edition.** The same code now builds two editions: the full one (GitHub Releases / Obtainium, the four modes, APK) and the **Play** edition (Sonos + TIDAL only, no lyrics, no notification access, AAB). The Play edition shows a welcome note once (*"Welcome to IsmaVibe 🎧 This edition works with your Sonos speakers and TIDAL…"*) and leaves the other modes out of the menu, the guide, Settings and About. Same app id and signing key, so settings carry over. Performance: none.
- **Founding testers.** About gets a 🏅 *Founding testers* section (vibedeck/testers.json), and when a tester's favorite song plays the narrator dedicates it to them: *"…«Livin' On A Prayer», from '86. Ana's favorite!…"*. Both editions. Performance: none (a small JSON read once).
- **The narrator stays quiet on a fresh install.** It used to present whatever the Sonos had queued as soon as the app found the speakers, before anything was set up. Now it waits until IsmaVibe is set up (or in demo mode) and music is actually playing.
- Privacy policy for every edition: docs/PRIVACY.md.

## 0.13.1

- **About shows this install's anonymous number** (the random number the active-user count uses), with the mode and version, e.g. `7a4cd88dd42a7605 · tidal 0.13.1`. It lets you recognise your own devices on the counter; it says nothing about you. The number is now saved from the first start, so the one shown is the one that's counted. Performance: none (one small request when About is drawn).
- The active-user count now keeps the **country** the signal comes from (never the IP), see Privacy in the README.

## 0.13.0

- **One app for every situation.** IsmaVibe for Sonos and IsmaVibe Rebel Edition are now one app. Open the menu at the top of the deck (Sonos Mode, TIDAL Mode, YT Mode or YT Pear Mode) and pick where the music plays: **🏠 Sonos at home** (TIDAL), **📱 TIDAL here**, **📱 YouTube Music here** (Premium) or **💻 Pear on a PC**. A fresh install asks first; Sonos users keep their settings and stay on Sonos. Settings shows only what the chosen mode needs (Sonos, TIDAL keys, Pear's address). Performance: none while you use it; switching rebuilds the player and the catalog once.
  - Everything from the Rebel Edition comes along: YouTube Music suggestions without keys, Pear Desktop on a PC, the TV app finding the PC by itself, and *Escuchar aquí* (Pear's sound on the TV).
  - In the Android app, *Pear on a PC* finds the PC on your Wi-Fi and shows its deck; choosing another mode in the menu brings IsmaVibe back to the phone.
  - The BPM display range follows the catalog: as it comes with TIDAL, 78–156 with YouTube Music (both can be changed in Settings).
- **A "now playing" notification on Android**, also on the lock screen: what the DJ is doing (*DJ in charge*, *DJ on standby* or *DJ only suggests*, plus the energy filter, the country you're exploring and where it plays), the song now with its cover, the next one (from the queue, or the one the DJ will pick) and **⏮ ⏯ ⏭** and **Stop**. Spanish or English, following the phone. Works in all four modes, also when the app shows a PC's deck. Performance: very light; a summary of a few hundred bytes every 2 s with the screen on and every 5 s with it off, redrawn only when something changes, each cover downloaded once as a small thumbnail. Off on TVs in *Pear on a PC*.
- Phones: the deck scrolls when it doesn't fit (big system fonts, a header on three rows) instead of cutting the player off, and the bottom stays clear of Android's swipe-up gesture. Swiping up or down on the progress bar no longer moves the song: only a tap or a sideways drag does. When the deck doesn't fit, a ↕ "Scroll" sign shows over it for 3 seconds (when it opens, and again if turning the phone makes it stop fitting) and goes away at the first scroll. Performance: none; one size check when the deck opens or the screen size changes, and a CSS animation only during those 3 seconds.
- TIDAL or YouTube Music on the phone: when the app won't start one particular song (not in its catalog, or its search answers with another version), IsmaVibe no longer opens the app in front of the deck or shows "didn't accept the song" over and over. It skips that song, doesn't suggest it again, and plays the next one. A remix credited to the remixer (TIDAL lists "Promises (Skrillex & Nero Remix)" under Skrillex) now counts as started. Performance: none.
- **🎙 The narrator.** Like a radio DJ: near the end of each song it announces the next one, timed to finish about 10 seconds before the song ends: *"Coming up, taking it down a notch: Bon Jovi, "These Days", from ’95. Jon Bon Jovi on vocals, Tico Torres on drums and Hugh McDonald on bass. Mid-tempo nineties rock, about 90 BPM. Enjoy!"* The lead-in changes ("Coming up", "Next up", "Up next", "Right after this", "Stay tuned for"…), and so does the casual send-off ("Enjoy!", "Have fun!"…). When you turn it on it presents the song playing; after that it only talks about the next one (or presents a song nobody announced, if someone skipped). If nothing is queued, the Auto-DJ picks the next song right then and queues it, so what's announced is what plays. Turn it on or off with the 📻 RADIO button in the player, on the device that should talk (a tablet next to the Sonos, the phone, the PC). English by default, Spanish in Settings.
  - **With Sonos, the voice comes out of the speakers**, on every speaker of the group: Sonos plays it over the music and lowers the music by itself, without stopping the song or touching the queue (Sonos's local audio-clip API, the one Home Assistant uses for announcements). With Kokoro on the PC the speakers play Kokoro's voice; with the app on a phone or tablet, the phone records its own voice to a short WAV and the speakers play that. If the speakers can't take it, the device talks instead, as before. Performance: one short local connection to the speaker per announcement; the speaker does the mixing.
  - In the Android app the narrator runs in the app's background service, so it keeps talking with the app in the background or the screen off. It reuses the small summary the notification already reads (no extra polling); one request for the words per song and one WAV if the PC has Kokoro. With the narrator on, the phone keeps its CPU awake (screen off) so it talks on time, which costs a little battery.
  - Who sings and plays drums and bass, for the year of the song, from MusicBrainz's band memberships; the year from the song's first release; BPM and genre from the deck's usual sources. What isn't known is left out. No AI and no account: the phrases are templates.
  - The voice: **Kokoro** (a free, natural-sounding speech model, Michael by default) when IsmaVibe runs on a PC: pick it in Settings and the PC installs it and downloads it once (about 120 MB), then it works offline. In the Android app on a 64-bit phone or tablet, **Michael runs on the device itself**: pick *Michael · Kokoro* in Settings and the app downloads it once (~122 MB: the Kokoro v1.0 int8 model, the English word list, a few eSpeak NG files for names the list doesn't know, and only Michael's slice of the voices file) and makes each line with sherpa-onnx, for the phone and for the Sonos speakers. TVs, 32-bit devices and Spanish keep the device's own voice (Android's text-to-speech in the app, the browser's elsewhere).
  - While it talks, the music goes down: Sonos and Pear through IsmaVibe, TIDAL and YouTube Music on the phone by Android itself. It comes back up when it's done (30 s at most).
  - Performance: off by default. Turned on, one MusicBrainz lookup per new song and per new artist (cached in vibedeck-lineup.json). With Kokoro, the PC spends about a second of CPU per intro (made ahead for the next song) and holds ~300 MB of RAM once loaded; phones and TVs only play a ~100 KB WAV. With the device's voice, nothing to download. Michael on a phone or tablet: a few seconds of CPU per song (about as long as the line itself on a recent phone), started ~110 s before the end so it's ready in time (if not, the system voice says it), ~300 MB of RAM while the narrator is on (freed when it's off), and the APK grows ~9 MB (sherpa-onnx + ONNX Runtime, 64-bit only).
- **New defaults for the narrator** (for anyone who hasn't changed them): voice **Michael (Kokoro)**, **English**, volume **well above the music**. On a PC, Kokoro installs and downloads itself in the background the first time (~120 MB); in the Android app on a 64-bit phone or tablet, Michael downloads himself once on Wi-Fi (~122 MB, never on mobile data). Until he's ready, the device's own voice speaks. TVs and 32-bit devices keep the device's voice. Performance: that one-time download; after that, as before.
- **The AI host works ahead:** from the start of each song it writes the line for the next one (the queued song, or the one the Auto-DJ will pick, which is then the one it queues). If the AI fails or makes something up, it tries again up to 6 times, further apart each time (20 s, 40 s, 60 s…), until about 100 s before the end; only then does the template host speak. It only works ahead while some device has the radio on (asked the narrator in the last 45 minutes). Performance: a state check every 5 s while the AI host is on, and usually one AI request per song (up to 6 if it keeps failing).
- AI host with Gemini: when Google's model is overloaded ("high demand", HTTP 503) it tries once more and then a Flash-Lite model, before the template host speaks.
- AI host: "Try an intro" now says why the AI didn't speak (Google didn't accept the key, quota used up, too slow, or a made-up fact that was dropped). Gemini finds by itself the current Flash model the key can use if the default name stops working.
- Fix: on narrow phones or with big system fonts, the player spilled out of its card (ⓘ, the song's length and CAMELOT were cut off). It now always fits: below 400 px wide it tightens up, the radio button reads 📻 ON / OFF and the speaker icon next to − + goes away.
- **New player, DJ-console style:** the BPM and the key (Camelot) read out big on each side of the controls, and the play button is wrapped in a ring that fills as the song plays. ♡ and ⓘ moved to the volume row, the volume buttons are lighter, and the album is hidden when it's just the artist's name again ("Billy Idol · Billy Idol"). Same design on phones, tablets, TVs and PCs. Performance: none worth noting (the ring is one SVG circle, updated only when it visibly moves).
- **🤖 The radio host's lines, written by an AI** (Settings → Narrator → *What the host says*), free either way:
  - **AI on this PC (Ollama):** a small open model (Gemma 3 4B by default, about 3 GB, downloaded once from Settings) running on the PC with [Ollama](https://ollama.com). Offline; nothing leaves the PC.
  - **AI in the cloud (Gemini):** Google's Gemini with your own free key from Google AI Studio. Only the song's name and its facts are sent.
  - The AI never looks anything up: it gets the facts IsmaVibe already has (title, artist, year, who sings and plays, genre, BPM, faster or slower than the last song) and writes only the style. Every line is checked before it's said (length, the song and artist in it, no names or numbers that aren't in the facts); if it invents something, fails or is too slow, the template host speaks. One request per song, saved in vibedeck-dialog.json.
  - Performance: one request per new song, made ahead of time (~75–110 s before it's said). Ollama uses the PC's graphics card for a second or two (much longer on a CPU only) and ~3–4 GB of video memory while loaded (Ollama frees it after 15 minutes idle). Gemini costs the device nothing but a small web request. "Try an intro" in Settings shows a sample.
- **The narrator sounds like a live radio host.** An older song (20+ years) is introduced as a classic, by the singer's first name when the band has one lead singer: *"Here's another classic from James: "For Whom the Bell Tolls" by Metallica, from ’84."* (*«Aquí va otro clásico de James…»*); a solo artist goes by first name too. The same artist twice in a row is "back to back", a song from this year or last is "fresh" or "brand new", and now and then it names the station (*"This is IsmaVibe Radio."*, *"You're tuned to IsmaVibe Radio."*) or wishes you a good day or night (*"Enjoy your Saturday night!"*). Still templates and facts already looked up: no AI, no extra lookups. Performance: none.
- Phones and tablets: when everything fits, the deck no longer scrolls at all; it stays put like an app. It only scrolls when it really doesn't fit (big system fonts, a small phone, the pull-down open on a short screen). The records shrink a bit more before that happens, and the bottom margin is smaller. Performance: none (one size check per frame at most, only when something changes size).
- **📻 RADIO ON / OFF:** the narrator's switch moved out of the options into the player, next to the volume, as a radio button that reads RADIO ON or RADIO OFF. It comes ON by default (new installs and anyone who never turned it off); tap for OFF, remembered per device. With several screens ON at once, the Sonos speakers say each announcement only once. Performance: with the radio ON in the Android app, the phone keeps its CPU awake so the narrator talks on time (a little battery); OFF costs nothing.
- **Narrator voice volume** (Settings → Narrator): *same as the music*, *a bit louder* (default) or *well above the music*. With Sonos it sets the clip's volume from the music's (×1, ×1.25 + 4, ×1.5 + 10) and how far the music goes down when this device speaks; on the phone and in the browser it sets the voice's own volume. Performance: none.
- Phones: the option buttons (favorites, DJ mode, themes, narrator, night mode, help, refresh, settings, full screen) fold into a pull-down that opens with the ⌄ button (on the second line, next to Auto-DJ) and closes by itself after you pick something (or with Back). The first time, it opens a little and closes again so people know it's there. Tablets, TVs and PCs keep the row as it was. Performance: none (a CSS transition).
- The active-user signal now says the mode (`sonos`, `tidal`, `ytmusic` or `pear`) instead of the edition. Still nothing personal.
- The repository is now **github.com/latchdrift/IsmaVibe** (old links redirect).

## 0.12.1

- **Fixed: the suggestions kept refreshing every couple of seconds** when the playing song has no BPM in the databases and nothing can estimate it (the phone app, or a song with no preview). IsmaVibe tried to listen to it again on every rebuild, and every try redrew the records. Now each song is tried at most once every 10 minutes, and the records only redraw when something new was learned. Performance: better, fewer lookups and redraws.
- **About.** The quick guide (❓) ends with an *About* section: technical thanks to every piece IsmaVibe stands on, grouped and folded (the music services, the data that gives each song meaning, what makes it run on any screen, and the people who gave it a soul), followed by why it was built, signed by Isma. Same text in the README, in English and Spanish. Performance: none, it's text shown only when the guide is open.

## 0.12.0

- **New name: VibeDeck is now IsmaVibe.** We found that many other projects already use the name VibeDeck for very different things (music player apps in the stores, a dating app, a hardware controller, AI-coding tools and dozens of GitHub repositories), so the project now has a name of its own: **IsmaVibe**, from Ismael. Same app and features. The Android app updates as usual and keeps your settings, favorites and saved countries, and the old GitHub links redirect to the new ones.
- The "TIDAL on this device" notice fits phone screens (button below the text).
- Performance: no change.

## 0.11.0

- **No Sonos? TIDAL on this device (beta, Android app).** Setup now asks *where the music plays*. Choose **TIDAL on this device** and VibeDeck drives the TIDAL app on the same phone or tablet, like a remote, with every deck feature: suggestions, BPM and key, Auto-DJ, DJ mode, Explore a country and favorites.
  - Reads and controls TIDAL (song, cover, position, play/pause, next, previous, seek, volume) through Android's public media-session API. Needs *Notification access* once; VibeDeck reads no notifications.
  - VibeDeck keeps its own "up next" and starts each song when the current one is about to end (or right when TIDAL jumps to a song of its own at the end).
  - To start a particular song it tries play-from-link, play-from-search, the Assistant's play intent and the song's link, and remembers the one TIDAL accepts.
  - The deck shows a notice with a button when the permission is missing or TIDAL isn't playing yet.
  - Ideas from KDE Connect and Google's Media Controller Test (open source).
  - Tapping ⏭ or ⏮ now says what it did ("Starting «song» in TIDAL…"), and taps while a song is starting are ignored, so there are no double skips.
  - The center record shows TIDAL's cover even when TIDAL shares it as a picture instead of a link (one small image per song).
  - Songs whose title comes as "Artist - Title" are found in the catalog too (BPM, key and suggestions).
  - More ways to start a song (TIDAL's own `tidal://` link), and ⏭ always moves on: if TIDAL refuses VibeDeck's pick, it plays TIDAL's next instead.
  - `/api/diag` shows what your TIDAL version accepts and the last tries, to fine-tune it.
  - TIDAL only keeps the one song VibeDeck started, so its own ⏭/⏮ go nowhere. Now ⏭ plays the best suggestion right away (what the Auto-DJ would pick), and ⏮ goes back to the start of the song, or, tapped again in the first seconds, to the song before.
  - Play-from-search goes first: it's the one TIDAL for Android obeys, so songs change in about a second.
- Phones: the vibe filter (All / ⇔ / ⇧ / ⇩, full names on long-press) and the country picker (Explore a country) now show on narrow screens too, sharing one row above the queue. The player below is more compact so the volume always fits.
- Performance: very light. A local call twice a second to read the player, no extra network.

## 0.10.4

- **Favorites (♥).** Tap ♥ next to the playing song, or in any suggested record's window, to save it. The ♥ button at the top opens your list: ▶ plays one now, ⏭ after the current song, ✕ removes it, and ＋ All sends them all to the queue. They're kept on the PC in `vibedeck-favorites.json`, so every screen sees the same list (and the PC updater never touches it). Performance: a tiny file, read only when the list is opened or changes.
- **The DJ travels.** In DJ mode he goes to the country picked in "Explore a country" (or, with none picked, to the playing artist's country), and the stage changes with it:
  - a fan's **scarf in that country's flag colors** around his neck, and **bunting** in the same colors across the stage, swinging to the beat (about 210 countries);
  - a **landscape by region**, all of our own design and each with something that moves to the BPM: mountains with a gliding bird, a beach with waves, desert dunes under the stars (with cacti for Mexico), a savanna sunset, temple roofs with swaying lanterns, a skyline with windows lighting up, a jungle with blinking flowers, open plains, a fjord under the northern lights, and an old town;
  - a bits message: *"The DJ is now in (country)"*.
- Band easter eggs keep priority over the trip.
- Performance: same as DJ mode. Everything is drawn in the same tiny canvas, about 4 times a second, with no network.

## 0.10.3

- **Explore a country (🌎).** The country button now lists every country in the world, not only the ones in the song's radio. Pick one and VibeDeck goes and finds its music:
  1. its best-known bands and singers, from [Wikidata](https://www.wikidata.org) (ordered by how many Wikipedias write about them);
  2. their songs on TIDAL;
  3. the BPM and key of each song.
- While it works, a glowing, blinking notice over the turntable says what it's doing right now ("gathering music from…", "searching songs… 8 of 24 artists", "measuring BPM and key…") with a progress bar.
- Then the records around the turntable fill with that country's music, the closest to the playing song first (BPM and key), re-ranked for every new song. Auto-DJ picks from it too, so it becomes a musical trip. "All" brings everything back.
- Each country is kept for two weeks in `vibedeck-explore.json`, so the second time it's instant.
- Performance: the search runs on the PC, in the background, only when a country is picked (about 25 searches plus the BPM lookups). Screens only show the notice, a light animation.

## 0.10.2

- **DJ mode has a new button:** a record with a lightning bolt in the middle (people thought the headphones meant "put your headphones on").
- **Band easter eggs.** Some bands make the DJ do something special. The first one is **Metallica**: the whole DJ screen turns into a dark graveyard of our own design (pale moon, bats, fog, a field of old tombstones, one of them LATCHDRIFT's with a zombie hand coming out of the ground to the beat), the DJ gets a gloomy look with candles on his booth, and he throws horns, points at you and gives an OK sign. Bits messages announce *"The DJ is now in (song) mode"* and, about 30% in, *"The DJ feels inspired by this one"*. More bands can be added with one line each.
- Messages in DJ mode now wait their turn, with a short pause between them, so they never cover each other.
- Performance: same as DJ mode. Everything is drawn in the same tiny canvas, about 4 times a second, no network.

## 0.10.1

- **Active-user count.** Once every 24 hours, VibeDeck sends one tiny signal so we can know how many people are really using it. It carries only a random install number (made the first time VibeDeck runs, it says nothing about you), the edition and the version. No personal information, no songs, no history, no cookies. It goes to [GoatCounter](https://www.goatcounter.com), an open-source counter that doesn't store IP addresses, set up to keep nothing else (no browser, screen, country or language). Demo mode sends nothing. Details in the README.
- Performance: a request of a few bytes once a day, plus a local check with the PC every hour. Nothing on the TV.

## 0.10.0

- **DJ mode (🎧).** A pixel-art DJ fills the whole screen and plays the music for you, like Google's "I'm feeling lucky": put on one song, trust the DJ, and he keeps going in that vibe (it turns on Auto-DJ **always** + **Keep**, and puts back what you had when you leave).
  - He's drawn in the colors of the theme you picked in Temas, with VibeDeck written on his booth.
  - He moves only to the beat of the song: a set of moves (grooving on both decks, scratching, listening on his headphones, pointing up, hands up) that change every 8 beats, calm moves on slow songs and party moves on fast ones. When the music stops or pauses, he stands still.
  - A banner across the top rolls the song and the band from right to left, in bits like the DJ (any letter works: ñ, accents…). It stops with the music too.
  - Bottom right: BPM and key, the time (like *9:15 pm*) and your city (like *Bogotá, Colombia*), taken from the device's time zone. All the text in DJ mode is in bits too, like the DJ.
  - Bottom left: VibeDeck's logo in bits, the record icon in the theme's colors and the name.
  - It closes with ✕ (top right, under the banner), Esc or Back on the TV.
  - The 🎧 button gives a short flash of light every 1.5 minutes, so people notice it and try it.
  - Performance: lighter than the deck itself. A tiny canvas (about 150×90 real pixels, scaled up without blur) redrawn only on each half beat, about 4 times a second at 120 BPM, with no network, no GPU effects and the deck hidden underneath so it isn't painted.
- **Spanish or English, on every screen.** Each screen follows its own device's language: Spanish on Spanish devices, English on everything else. You can also pick it in **Temas → Idioma** (Automatic / Español / English), and each screen remembers it. The deck, the quick guide, the menus, the messages, the settings page and the artist card all switch, and so do the country names and the Wikipedia review. Song titles, artists, lyrics and zone names are never translated.
- Performance: one small file (about 34 KB) loaded once. The text swap runs as the page changes, with no network and no GPU.
- **Artist info (ⓘ).** A small *i* button next to the name of who's playing opens a card over the deck:
  - Name, country (flag) and years active.
  - Members: current ones first, then past ones, with instruments and years when known.
  - A short review from Wikipedia: the Spanish article, or the English one if there is none.
  - It closes with ✕, by tapping outside or with Back on the TV.
  - VibeDeck's logo (each edition its own) sits in the card's bottom-right corner, next to a small spinning record (still in lite mode).
- Where it comes from:
  - Who it is, members, years and country: **Wikidata** (CC0). Its search only accepts an entry whose description says it makes music (a band, a singer…), so "Oasis" is the band, not the desert, and "Queen" is not a queen. Tested against the real API with 16 artists, all right.
  - The review: the artist's own **Wikipedia** article. The card credits Wikipedia, links to the article and states the CC BY-SA 4.0 license, as that license requires. No band photos (they are usually copyrighted).
  - MusicBrainz is only a quiet extra for bands whose members Wikidata doesn't list. If it's busy, it's skipped: the card never shows an error because of it.
- Performance: nothing runs until someone taps *i*. Then about 4–5 small requests to Wikidata and Wikipedia (fast, no 1-per-second limit), cached per artist: the second time it's instant. On the TV it's just a text card, no GPU.

## 0.9.1

- **Temas: one button for Styles and Colors.** The two header buttons are now a single **Temas** button. It opens one menu with two sections, *Estilos* and *Colores*: side by side on wide screens and one under the other on phones. The menu stays open so you can pick both in one go; tap outside or press Back to close it. It also frees one spot in the header.
- Performance: none.

## 0.9.0

- **Styles and Colors, by [SERRAFON](https://github.com/SERRAFON).** Two new buttons in the header:
  - **Estilos**: *Original* (records around the turntable), *Row* (a bigger turntable with the records in a row below, best first) or *List* (the records in a column on the right, best on top).
  - **Colores**: the palette of the whole room, background included: Original, Ocean, Fire, Emerald, or **To the beat**, where each song takes the color of its key on the Camelot wheel (keys that mix well get neighbouring colors), the background light pulses on its BPM and the colors drift bar by bar while it plays.
  - Each screen remembers its choice. Night mode always wins; picking a color turns it off. Menus work with the TV remote and the keyboard.
  - Performance: the layouts cost nothing extra. *To the beat* animates one full-screen light layer on the beat (GPU, very light) and changes the colors once per bar; in lite mode (weak TVs) the pulse is off.
- On phones, the zone selector keeps a minimum width so its name stays readable.
- **Country filter (🌎).** A new selector next to *All / Keep / Raise / Lower* lists the countries of the artists in the song's radio, with flags and counts. Pick one and only its artists show, searched across the whole radio (about 24 songs), not just the 6-8 records on screen. It combines with *Keep*. The choice is shared by every screen and remembered. **Auto-DJ** gives that country priority and, if the radio has none, keeps the music going with the rest. The playing artist's country shows as a flag chip next to BPM and key.
- The country comes from MusicBrainz, in the same lookup as the genre: no extra requests. Artists cached by the previous version are looked up once more to get it. Collaborations count the first artist; artists MusicBrainz doesn't place stay without a country.
- **iPhone and iPad:** "Add to Home Screen" in Safari now opens VibeDeck like an app, with its own icon and full screen.
- Performance: no extra network for new artists; the first time after updating, cached artists are asked again one per second in the background. Nothing changes on the TV or the phone (a dropdown and a few chips).

## 0.8.5

- **Volume on touch screens: − / + buttons.** On phones and tablets the volume slider is replaced by two buttons, so Android's "swipe up to go home" gesture can't change the volume by accident. Each tap moves 2 points below 20 (where each point is louder) and 5 above. The PC and the TV keep the slider.
- Performance: none (two buttons and a CSS rule).

## 0.8.4

- **"Keep" stays in the same kind of music.** With *Keep ⇔* on, only records with a similar tempo **and** the same family of music or a close one light up: rock with metal, punk or blues; salsa with merengue, bachata or cumbia… never rock to salsa or country. Records whose genre isn't known yet are half lit. The choice is shared by every screen and remembered, and **Auto-DJ follows it too**: it picks the same family first, then a close one, and if nothing fits it doesn't queue a jump. *Raise* and *Lower* can still change genre on purpose.
- How: the genre of each suggested artist comes from MusicBrainz (what people file them under), else from Deezer, and is cached per artist.
- Performance: the first time an artist shows up, MusicBrainz is asked one artist per second, in the background, so a list of 10 new artists takes about 10 s to fill in; the deck works normally meanwhile. After that it's all cached. Nothing changes on the tablet or the TV.

## 0.8.3

- **Updates itself on the PC.** `start-windows.bat` now asks GitHub for the latest release when it starts; if it's newer, it downloads it and replaces the program files, then starts. Your `config.json`, the signing key, caches and anything else of yours are never touched. No internet? It starts with the version it has. Turn it off with `"auto_update": false` in `config.json`. (This version still has to be copied by hand once.)
- **BPM range on screen** (Settings): show every BPM inside 78–156 or 90–180, like DJ software, or as it comes (default). Display only: the vibe score and Auto-DJ already treat half and double time as compatible.

## 0.8.2 — 2026-12-20
- **No more stale genre.** The genre line clears the moment a song ends or changes and shows "Cargando género…" until the new one arrives; an answer that belongs to another song is never shown (same check for lyrics).
- **Full genre names.** Deezer's shortened genres are written out ("Alternativo" → "Rock alternativo", "Electro" → "Electrónica"), and a sub-genre that only repeats the main one in English ("alternative rock") is skipped.
- **Main genre double-checked.** Deezer files whole albums under one genre and sometimes misses (Three Days Grace as "Pop"). The main genre is now checked against the song's or artist's MusicBrainz genres; when they point to another family (rock, metal, salsa…), that family wins. Broad Deezer genres that cover it ("Música latina" for a salsa song) are kept.
- **MusicBrainz busy? GetSongBPM steps in.** MusicBrainz allows about one request per second per network and answers 503 above that (easy to hit with VibeDeck on the PC, tablet and TV at once). After a 503 VibeDeck now rests 1 min, then 2, 4… up to 30 min, and meanwhile takes the artist's genres from GetSongBPM (same key as BPM/key) to check the main genre and fill the sub-genres. A failed genre retries every 90 s instead of 20 s.
- **No more double tempo.** Deezer reads some songs at twice their tempo (Creep, Last Resort, Going Under all showed 175 BPM). When Deezer and GetSongBPM disagree by about 2×, the lower one wins; tempos cached before 0.8.2 at 160 BPM or more are asked again.
- **Manual matching stays in one octave.** The preview analysis (PC and Android) now scores each tempo together with its half and double and reports it between 78 and 156 BPM, like DJ software, instead of flipping octaves (92 → 184).
- If MusicBrainz can't be reached, the console shows a warning with the reason.
- **Sturdier sub-genres.** The MusicBrainz ISRC lookup now asks only for the standard includes (artists, genres), and if that lookup fails the artist's genres are still used.
- **Faster genre.** It no longer waits for the suggestions to be built: it looks up just the song's ISRC (already cached) and goes straight to Deezer and MusicBrainz.

## 0.8.1 — 2026-12-20
- **Genre and sub-genres.** A new line under the song shows the main genre in the accent color and up to two sub-genres, like *ROCK · Hard rock · Glam metal*; it also shows under the record in lyrics mode. The main genre comes from Deezer (the album's genre, matched by ISRC) and the sub-genres from MusicBrainz community genres for the recording, or the artist's when the recording has none (hover to see which). MusicBrainz is queried at most once per second with VibeDeck's own User-Agent, and everything is cached on disk.
- Title and artist lines are a bit smaller to make room.
- **Night mode.** A new moon button turns everything to grayscale: covers, rings, arrows, buttons, lyrics. It swaps the color palette instead of filtering the whole screen, so it adds no work per frame (safe on TVs). Remembered per screen.
- **Compact Auto-DJ.** The three Auto-DJ options are now icons (⏻ off, end of queue, ∞ always) with their full name on hover, which frees room in the header; on phones it shares the second row with the settings buttons, so the records get more space.

## 0.8.0 — 2026-12-20
- **Lyrics mode.** A new lyrics button turns the deck into a sing-along screen: the record spins on the left with the Auto-DJ status and the BPM and key chips under it, and the lyrics scroll on the right, with the line being sung lit up. Synced lyrics follow the song to the line (seeking moves them too); songs with only plain lyrics scroll smoothly with the progress; instrumentals and songs without lyrics say so. Works with the TV remote (Back closes it) and remembers per screen if it was open. Lyrics come from [LRCLIB](https://lrclib.net) (no key needed), matched by title, artist, album and duration, cached on disk, and VibeDeck backs off if LRCLIB asks it to wait.
- **Quick guide.** The first time VibeDeck opens on a screen, a short guide explains every symbol: the vibe score ring, the green ⇧ / yellow ⇔ / blue ⇩ energy arrows, BPM and Camelot key chips, estimated values with ~, *unmatched* and manual matching, the filters, Auto-DJ modes, the queue, progress ring and needle, and the status dot. Open it again any time with the new **?** button. Works with the TV remote (OK closes it, Back too).
- **Closer means better.** The records with the best vibe now hug the center record, best one at the top right and then clockwise. The ones that don't fit around it go to a second, outer line. On cramped screens (a phone sideways) it falls back to a single ring, still best first.
- **Filters highlight instead of reshuffling.** Todo / Mantener ⇔ / Subir ⇧ / Bajar ⇩ light up the records with that energy and dim the rest, so nothing moves and the distance keeps meaning the vibe. *Todo* is the default now.
- Record labels no longer overlap the record below them (the layout now measures the real label size, also with the bigger TV fonts).

## 0.7.5 — 2026-12-20
- **Manual matching runs on its own.** When neither Deezer nor GetSongBPM knows a song, VibeDeck now listens to its 30-second preview and estimates BPM and key automatically, for the song playing and for unmatched suggestions. No tap needed. The *manual matching* chip and the "(unmatched - manual matching)" note still show, so you know the values (with a ~) are estimates; the chip pulses while it listens.
- New Setup switch **Manual matching automático** (on by default). Turn it off to go back to the on-demand button.
- Fixed a race where a very fast estimate could be missed until the next song.
- A small "by latchdrift" signature under the VibeDeck logo.

## 0.7.4 — 2026-12-19
- **The needle follows the song.** The tonearm drops on the outer groove when a song starts and walks toward the label as it plays, ending just outside it. Seeking moves it too.
- **Settings reachable with the remote.** The ⚙ button now takes focus with the arrows, and the Setup page can be used with a TV remote too: arrows jump between fields and buttons, OK toggles switches and options.

## 0.7.3 — 2026-12-19
- **Full or lite, picked per device.** The Android app checks the device when it opens: 32-bit systems, low-RAM devices and chips with few cores go straight to the lite mode. On everything else the deck starts in full mode, measures its own frame rate for 3 seconds the first time, and keeps full only if it stays smooth. So a strong TV (or tablet) gets the blurred cover background and all the spinning records, and a weak one stays smooth.
- **New setting: Visual effects on this screen** (Setup): Automatic, Full or Lite, saved per screen, with what was decided and why, and a button to measure again. Browsers on a PC keep full unless you choose otherwise.

## 0.7.2 — 2026-12-19
- **Smoother on TVs.** On Android TV the deck uses a lighter drawing mode: no live blur behind the records, no drop shadows redrawn every frame, the small records stand still and the progress bar updates a few times per second. Weak TV chips no longer stutter or draw dark boxes around the turntable. Any screen can use it with `?lite=1` (and `?lite=0` turns it off).
- **Recovers from freezes.** If the page stops answering (frozen record, remote ignored), the app now notices within seconds and reloads it on its own, instead of needing a force close. Same if Android kills the page in the background.
- **No more "Webpage not available" at start.** The app waits on its splash screen until the server is ready.
- The album cover on the records is clipped to a circle on every device.

## 0.7.1 — 2026-12-19
- **Android TV.** VibeDeck now installs on Android TV / Google TV and shows up in the TV's app row with its own banner.
- **32-bit ARM support.** Most Android TVs (and older phones and tablets) run 32-bit Android, where the APK used to fail to install. The app now ships for both 64-bit and 32-bit ARM (Python 3.11 inside the app).
- **Remote and keyboard control.** Arrow keys move between the records and buttons with a clear highlight, OK/Enter selects, Back/Esc closes the queue and the song sheet, and left/right on the progress bar jumps 10 seconds.

## 0.7.0 — 2026-12-19
- **Queue panel.** Tap **EN COLA** (it shows how many songs are left) or the queue row to open the whole Sonos queue: what already played, what's playing and what comes next. The song you just added is highlighted.
- **Move through the song.** Drag or tap the progress bar to jump to any part of the song (a time bubble shows where you land).
- **Know where your song went.** After queueing you see "✓ Plays after this one" or "✓ Added at #5 (3 before) · plays in ~12 min".
- **Auto-DJ respects people.** In *Always* mode, if someone queued a song during the current one, Auto-DJ lets it play first and doesn't add its own pick. Right before acting it reads the Sonos queue again.
- **Friendly connection warning.** The big red error banner is gone. When the WiFi or Sonos drops, a small "Reconnecting…" pill shows (details on tap), the deck dims and keeps its place, and you get "✓ Connected again" when it's back.
- **No more suggesting the song that's playing**, even when TIDAL lists it under another release or artist spelling ("Jorge Ben" vs "Jorge Ben Jor", "(Remastered)").
- **Layout for phones and big TVs.** The orbiting records never overlap each other or the center LP, the LP grows to use the free space, and big screens get larger text.

## 0.6.0 — 2026-12-19
- **Manual matching.** When a song is *unmatched*, a **manual matching** button appears next to it. Turn it on and VibeDeck listens to the song's 30-second Deezer preview and estimates its BPM and key (shown with a ~, like *~128 BPM*). It also estimates the unmatched suggestions. It switches itself off when the next song already has data in Deezer / GetSongBPM, and keeps listening while songs stay unmatched.
- On Android the analysis is native Kotlin (Android's own decoder), so the app barely grows. On a PC it uses numpy + miniaudio, installed by `start-windows.bat`.
- Estimates are cached, so each song is listened to only once.

## 0.5.1 — 2026-12-19
- **"unmatched" tag.** When neither Deezer nor GetSongBPM knows a song's BPM or key, a small dashed *unmatched* chip shows under the title (and in the record's action sheet), with a tooltip explaining why. No more guessing whether it's a bug.
- Docs: updated Windows setup guide.

## 0.5.0 — 2026-12-19
- **Real vibe: BPM and key.** VibeDeck now looks up each track's BPM on Deezer (matched by ISRC, no setup) and its key on GetSongBPM (free API key, new field in the setup screen). The vibe score finally uses tempo and the Camelot wheel, and the *Raise/Lower* energy filter works. Lookups are cached on the device, so each song is checked once.
- **Remembers your zone.** The zone you pick in the deck is kept for the next start.
- **License changed to GPL-3.0-or-later.** VibeDeck stays free and open, and copies or modified versions must stay open too. v0.4.0 and earlier were released under MIT.
- README: a note before we start, why Sonos + TIDAL, and credits.

## 0.4.0 — 2026-12-18
- **Android app.** VibeDeck now runs as an Android app: the same Python server runs inside the app (via Chaquopy) and the deck opens full screen. A background service with a notification keeps Auto-DJ going with the screen off.
- **Setup screen** (`/setup`, gear button): Sonos speaker IP and room, TIDAL Client ID/Secret, country, Last.fm key and demo mode, saved on the device. First launch opens it automatically. Secrets are never sent back to the browser.
- **Automatic builds.** GitHub Actions builds the APK; tagged versions are signed and attached to a GitHub Release. `scripts/make_signing_key.py` creates the signing key.

## 0.3.0 — 2026-12-18
- New turntable UI. The song that's playing is a big spinning LP in the middle, with its cover as the record label, a progress ring and a tonearm that drops when it plays and lifts on pause.
- Suggestions orbit around it as smaller spinning records, each with its vibe score and energy arrow, best match on top. They fly in when the song changes.
- Bottom transport bar (title, progress, controls, volume) and a compact queue row. Phones get the same layout with 6 orbiting discs.

## 0.2.0 — 2026-12-18
- **Auto-DJ.** Three modes with a switch in the UI: off, at end of queue (default) and always. It runs in the server, avoids the current artist and the last artists it picked, and never re-adds songs that are already in the queue.
- Suggestions skip every song already in the Sonos queue, not only the upcoming ones.
- The current song uses TIDAL's 640px cover. Sonos speaker artwork is proxied through the server so any browser can show it.
- Sonos reads retry once with fresh discovery instead of failing, and failed suggestions retry by themselves. Fixes "No Sonos speaker found yet" on track change.
- `/api/debug/tidal?id=` returns what TIDAL sends for a track.

## 0.1.0 — 2026-12-18
First version.
- Python server (stdlib HTTP + SoCo + requests)
- Tablet/phone UI with now playing, vibe-matched suggestions, energy filter and one-tap queueing
- TIDAL catalog API client (client credentials), Last.fm fallback
- Demo mode, offline tests, Android (Termux) and Windows guides
