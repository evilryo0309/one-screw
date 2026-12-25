# How it plays

The town runs and crashes. You turn time back on the dial, put your one screw into one moving part at one moment, and the town runs on. It ends well when nothing crashes and every cart still does its job.

This page says how the game plays, and the checks hold it to that. The town, its parts and its three accidents are in [The town](TOWN.md). It can be drawn in more than one way, so nothing here says how a thing is drawn. [What a look must offer](#what-a-look-must-offer) is the only link between the two.

Seconds in this page are town seconds, the ones on the dial, unless it says "real".

## The first minute

1. The name shows while the town loads, and a thin bar fills as its files arrive. The town comes up already running, 3.5 s before the crash, with the name still above it.
2. It crashes. Everything stops, a red ring marks the spot, and the dial gets a red mark.
3. The hand goes back 1 s by itself, the town goes back with it, and it crashes again. Once only. The words say **Turn time back**.
4. The player turns the dial. The whole town follows the finger.
5. The finger lifts and time stands still. A small screw hole shows on all seven parts. The words say **Stop one part. Everyone must arrive.**
6. The player presses a part. It lights up and shows its name. The finger lifts, the screw goes in, and the town runs on by itself.
7. The run ends, and one line says what the screw did.

The player tries again with one tap on the town. Nothing is locked, nothing is counted, and nothing can be lost.

## Order of the accidents

1, 2, 3 are the second lift, the late boat and the low crate. The page shows only the numbers, because the names give the answer away.

## States

| State    | What it is                                                                                                                                                                               | It ends when                                                                                                           |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| Opening  | The accident plays from 3.5 s before its crash, at normal speed                                                                                                                          | It crashes: Swinging the first time, then Resting. A touch on the dial: Turning. Any other touch: Resting at the crash |
| Resting  | Time stands still                                                                                                                                                                        | The dial, the town, the screw or the hub is touched                                                                    |
| Turning  | Time follows the finger                                                                                                                                                                  | The finger lifts: Resting                                                                                              |
| Aiming   | Time stands still and the part under the finger is lit                                                                                                                                   | The finger lifts on a part: Driving. It lifts on nothing: Resting                                                      |
| Driving  | The screw goes in, 0.5 s real. Touches do nothing                                                                                                                                        | The screw is in: Running                                                                                               |
| Running  | The town plays                                                                                                                                                                           | The run ends: Resting. A touch on the dial: Turning. A tap on the hub: Resting                                         |
| Swinging | The hand moves by itself, 0.3 s real each way. It shows the dial after the first crash, answers a press at the crash, and goes back to the screw's moment when a tap takes the screw out | It arrives: Resting. While it shows the dial, a touch on the dial takes over: Turning. Other touches do nothing        |

**The end of a run is a place, not a state.** The ending, its words and the **Next** button show whenever the hand stands on the last moment of the run. They go when the hand leaves it and come back when it returns.

Two runs exist at most: the accident left alone, and the player's own run with the screw in it. The dial always moves through one of them, from 0 to its last moment, and stops hard at both ends.

## What a touch does

| Touch                                     | What happens                                                                                                                               |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| Drag on the dial                          | Time moves as far as the finger goes round. Only the change counts, so the hand never jumps to the finger                                  |
| Cross the middle of the dial              | Nothing. Inside 0.35 of its radius the angle is too wild, so it does not count, and it starts anew outside                                 |
| Tap the hub, the same middle              | Runs or stops. At the last moment of a run it starts again from 0                                                                          |
| Press the town, screw on the table        | Time stops and the nearest part lights up, with its name above the finger. Slide to change it. Lift to put the screw in. Slide off to stop |
| Drag the screw off the table              | The same, but the screw floats 56 px above the finger and its tip does the picking. A mouse carries it at the pointer                      |
| Tap the screw on the table                | It stays there, and the words say how to use it                                                                                            |
| Let the screw go beside every hole        | It goes back to the table with a tink, and the words say that it missed                                                                    |
| Let the screw go where it lay             | It stays there. Within 16 px of its place it aims at nothing, also when a part passes right above it                                       |
| Press the town at the crash itself        | "Too late", a tink, and the hand goes back 1 s and returns                                                                                 |
| Tap the town, screw in it, time still     | The screw comes out, goes back to the table, and the hand swings to the moment it went in                                                  |
| Tap the placed screw at any time          | The same                                                                                                                                   |
| Turn back past the moment of the screw    | The screw comes out on the way                                                                                                             |
| Tap the town while the player's run plays | Nothing, so a tap out of impatience costs nothing. The dial, the hub and the screw itself still work                                       |
| Tap `1`, `2`, `3` or **Next**             | That accident begins with its opening, whatever was going on                                                                               |

One finger counts at a time. A second finger does nothing until the first has lifted, and a touch that the phone breaks off counts as lifted on nothing.

**Two fingers zoom the page**, in and out, on the buttons and on the town alike, because the words are small for some eyes. A pinch breaks off the touch that began it, so it never puts the screw in. While a finger turns the dial or carries the screw there is no zoom, so a thumb that rests on the phone spoils nothing. On a page that is zoomed already a pinch always works, so nobody is ever caught in it.

There is no confirm step, because every screw comes out with one tap.

**Picking.** The part whose screw hole is nearest wins, if the finger is within that part's reach. The look says how far the reach goes: half of the part's longer side on the screen, and never less than 44 px. Another part takes over only when its hole is 8 px nearer, so the light does not flicker.

**Holes.** They show on all seven parts at once, always the same, whenever the screw is on the table, time stands still, and the hand is not on the crash. They never hint at the answer.

**A bridge that is nearly flat.** For 0.1 s before it is flat the leaf already looks flat. A screw at that moment makes the tram wait for good, and the player cannot see why. So a screw that goes into the bridge at less than 5% open goes in at the nearest moment when the bridge is flat, at most 0.1 s away. The play code does this. The rules stay as they are. For the player the answer of accident 1 is then 5.90 to 7.70.

**The two marks on the dial.** Red is where a crash is known to happen. When the hand passes the old crash safely, the red mark goes out with a small click. A new crash gets its own red mark once the player has seen it. Blue is the moment of the screw.

### Mouse and keys

Moving the mouse over a part lights it, and a click puts the screw in.

| Key                      | What it does                                                            |
| ------------------------ | ----------------------------------------------------------------------- |
| Left, Right, or Down, Up | Time back or on by 0.1 s, with Shift by 1 s                             |
| Page Down, Page Up       | Time back or on by 1 s                                                  |
| Home, End                | First and last moment of the run                                        |
| Space                    | Runs or stops, unless a button has the focus                            |
| Tab                      | Dial, the seven parts, then the other buttons. A part with focus is lit |
| Enter                    | Puts the screw into the part with focus                                 |
| Backspace or Escape      | Takes the screw out                                                     |

The keys work from the first moment, without a click. The dial is a slider for a screen reader, the seven parts are real buttons that nobody sees, and the line of words is read out when it changes.

## How fast a run plays

The result is known the moment the screw goes in, so the run hurries through its dull parts.

| Where the hand is                                                               | Speed |
| ------------------------------------------------------------------------------- | ----- |
| From 0.4 s before the old crash to 0.2 s after it                               | 0.5   |
| From 1.2 s before a crash, an arrival or a cart's last stop to 0.8 s after it   | 1     |
| Everywhere else after the screw                                                 | 2.5   |
| The opening, and a run that the player starts with the screw still on the table | 1     |

Speed changes over 0.2 s real, never at once. The slow part comes at the old crash whether the town passes it or not, so it gives nothing away.

One frame counts for 0.1 s real at most, so a page that was hidden goes on where it stopped.

A run ends at its crash. Without a crash it ends 0.5 s after the last of these: the old crash moment, each job done, and the last move of each cart whose job stays undone.

Worked out for all 11,690 screws, in real seconds from the moment the screw is in to the end. The change of speed is left out, so the built game differs a little:

| Result         | Half of them within | The longest |
| -------------- | ------------------- | ----------- |
| The same crash | 2.9                 | 6.5         |
| Another ending | 7.7                 | 11.8        |
| Saved          | 8.5                 | 10.8        |

## What each part does

The rules were run for each part at each fiftieth of a second before the crash. Nothing here is a guess. "Same" means the same crash at the same moment. The last column is the key of the [line](#words) that the player reads.

|            | Same crash | No crash, a job undone | Another crash | Saved |
| ---------- | ---------- | ---------------------- | ------------- | ----- |
| Accident 1 | 46.4%      | 45.5%                  | 6.3%          | 1.8%  |
| Accident 2 | 47.6%      | 34.9%                  | 13.5%         | 3.9%  |
| Accident 3 | 57.4%      | 37.1%                  | 0.4%          | 5.1%  |

### Accident 1, the second lift

Left alone, tram and flour cart crash on the diamond at 12.72. The bridge lifts a second time at 7.6 for nobody, and the tram has to wait for it from 7.62 to 10.70.

| Part       | Screw at       | What happens                                                                   | Line           |
| ---------- | -------------- | ------------------------------------------------------------------------------ | -------------- |
| Bridge     | 0.00 to 2.54   | It is not up far enough, and the boat hits it at 2.92                          | `bridge.crash` |
| Bridge     | 2.56 to 5.98   | The boat gets through. The bridge never gets flat, and the tram waits for good | `bridge.tram`  |
| **Bridge** | 6.00 to 7.60   | **Saved.** It stays flat, and the tram crosses long before the cart            | `saved.bridge` |
| Bridge     | 7.62 to 10.68  | It stays open for nobody, and the tram waits for good                          | `bridge.tram`  |
| Bridge     | 10.70 to 12.70 | Same. The tram is already on its way                                           | `same.moment`  |
| Tram       | 0.00 to 12.56  | It never gets to the station                                                   | `tram.tram`    |
| Tram       | 12.58 to 12.70 | It stands on the diamond, and the cart runs into it between 12.74 and 13.04    | `tram.crash`   |
| Flour cart | 0.00 to 12.40  | The bakery gets no flour                                                       | `flour.flour`  |
| Flour cart | 12.42 to 12.68 | It stands in the tram's way, and the tram hits it between 12.74 and 13.18      | `flour.crash`  |
| Flour cart | 12.70          | Same                                                                           | `same.moment`  |
| Boat       | 0.00 to 2.90   | Same. The harbour light gets no crate either                                   | `same.moment`  |
| Boat       | 2.92 to 5.06   | It stands under the open bridge, which comes down on it at 5.36                | `boat.crash`   |
| Boat       | 5.08 to 12.70  | Same. It is already through                                                    | `same.moment`  |
| Crane      | 0.00 to 0.52   | Same. The crate hangs short of the rails                                       | `same.moment`  |
| Crane      | 0.54 to 1.00   | The crate hangs over the rails, and the cart hits it between 11.72 and 12.16   | `crane.crash`  |
| Crane      | 1.02 to 12.70  | Same. The crate is past the rails                                              | `same.moment`  |
| Mill       | 0.00 to 8.98   | The sack never lands, and the cart never leaves                                | `mill.flour`   |
| Mill       | 9.00 to 12.70  | Same. The cart has its sack                                                    | `same.moment`  |
| Signal     | 0.00 to 12.70  | Same, always                                                                   | `same.never`   |

### Accident 2, the late boat

Left alone, the boat hits the bridge at 13.36. The flour cart stands on the plate when the crane wants to swing, so the crane is held from 8.30 to 10.28 and the boat leaves late.

| Part           | Screw at       | What happens                                                                   | Line           |
| -------------- | -------------- | ------------------------------------------------------------------------------ | -------------- |
| Flour cart     | 0.00 to 3.70   | The bakery gets no flour                                                       | `flour.flour`  |
| **Flour cart** | 3.72 to 7.34   | **Saved.** Its flour is home, and it stands where nobody needs to pass         | `saved.flour`  |
| Flour cart     | 7.36 to 9.34   | It stands in the tram's way, and the tram hits it between 15.88 and 16.46      | `flour.crash`  |
| Flour cart     | 9.36 to 10.28  | It stands on the plate, and the crane never swings. The boat waits for good    | `flour.boat`   |
| Flour cart     | 10.30 to 13.34 | Same. The crane is already late                                                | `same.moment`  |
| Bridge         | 0.00 to 10.64  | It is not up far enough, and the boat hits it at 12.90                         | `bridge.crash` |
| Bridge         | 10.66 to 13.34 | The boat gets through. The bridge never gets flat, and the tram waits for good | `bridge.tram`  |
| Boat           | 0.00 to 12.88  | The harbour light gets no crate                                                | `boat.boat`    |
| Boat           | 12.90 to 13.34 | Same. It is already under the bridge                                           | `same.moment`  |
| Crane          | 0.00 to 11.88  | The crate never lands, and the boat waits for good                             | `crane.boat`   |
| Crane          | 11.90 to 13.34 | Same. The boat has its crate                                                   | `same.moment`  |
| Mill           | 0.00 to 0.48   | The sack never lands, and the cart never leaves                                | `mill.flour`   |
| Mill           | 0.50 to 13.34  | Same. The cart has its sack                                                    | `same.moment`  |
| Tram           | 0.00 to 13.34  | Same, always                                                                   | `same.never`   |
| Signal         | 0.00 to 13.34  | Same, always                                                                   | `same.never`   |

### Accident 3, the low crate

Left alone, the flour cart hits the hanging crate at 7.32. The signal shows the west way from 1.30 to 3.90 and then turns back. The cart leaves at 4.60 and takes the quay way.

| Part       | Screw at     | What happens                                                                                  | Line           |
| ---------- | ------------ | --------------------------------------------------------------------------------------------- | -------------- |
| Signal     | 0.00 to 1.28 | Same. It still shows the quay way                                                             | `same.moment`  |
| **Signal** | 1.30 to 3.90 | **Saved.** The cart goes to the bakery first and passes the crane long after the crate landed | `saved.signal` |
| Signal     | 3.92 to 7.30 | Same. It shows the quay way again                                                             | `same.moment`  |
| Flour cart | 0.00 to 7.30 | The bakery gets no flour                                                                      | `flour.flour`  |
| Crane      | 0.00 to 7.08 | The crate never lands, and the boat waits for good                                            | `crane.boat`   |
| Crane      | 7.10 to 7.26 | The crate hangs over the rails, and the cart hits it between 7.34 and 7.76                    | `crane.crash`  |
| Crane      | 7.28 to 7.30 | Same                                                                                          | `same.moment`  |
| Mill       | 0.00 to 4.58 | The sack never lands, and the cart never leaves                                               | `mill.flour`   |
| Mill       | 4.60 to 7.30 | Same. The cart has its sack                                                                   | `same.moment`  |
| Tram       | 0.00 to 7.30 | Same, always                                                                                  | `same.never`   |
| Boat       | 0.00 to 7.30 | Same, always                                                                                  | `same.never`   |
| Bridge     | 0.00 to 7.30 | Same, always                                                                                  | `same.never`   |

## Seeing why

A line of words after the run is not enough. Two signs in the town show the cause while the player turns the dial. Both come from the rules and hold in every accident, so neither is a hint.

- **The way.** Until the flour cart leaves the mill, the first stretch of the way it would take now is marked on the rails. When the signal passes its middle, the mark jumps to the other way with a clack. In accident 3 it shows the west way from 1.30 to 3.90, which is exactly when the signal is the answer.
- **The strain.** A part that wants to go and is held shakes a little and ticks. That is the tram before a bridge that is not flat, and the crane while a cart stands on the plate. A part with the screw in it never strains. In accident 2 the crane strains from 8.30 to 10.28, and without this sign nobody can see why the boat is late. The tram strains there too, from 12.32, before the bridge that is up for the boat.

Each job shows on its building. The station, the bakery and the harbour light turn on when the tram, the flour or the crate arrives, and off again when time goes back. At an ending without a crash, the one that stayed dark blinks three times.

## Words

One line at a time, above the town. It never covers the town, and it has no full stop in Chinese.

| Key     | When                                                                                                                                                                                                             | 中文                     | English                               |
| ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------ | ------------------------------------- |
| `name`  | The first opening                                                                                                                                                                                                | 一根螺絲                 | One Screw                             |
| `turn`  | At the first crash, until the dial is turned                                                                                                                                                                     | 把時間轉回去             | Turn time back                        |
| `pick`  | The first time the hand rests before the crash, until a screw goes in                                                                                                                                            | 鎖住一個零件，讓大家都到 | Stop one part. Everyone must arrive.  |
| `use`   | The screw on the table is tapped, not dragged                                                                                                                                                                    | 拖到零件上，或直接點零件 | Drag it onto a part, or tap the part. |
| `miss`  | The screw was carried off and let go beside every hole                                                                                                                                                           | 沒對準零件，再試一次     | It missed every part. Try again.      |
| `late`  | The town is pressed at the crash                                                                                                                                                                                 | 太晚了，再往回轉         | Too late. Turn back.                  |
| `take`  | 4 s real after the first ending that is not good, in place of its line. Also when the hand stands still before that ending with the screw in: after 1 s real, or after 4 s once the player has taken a screw out | 點一下小鎮，拿回螺絲     | Tap the town to take the screw back   |
| `all`   | 3 s real after the third save, in place of its line                                                                                                                                                              | 三場都救回來了           | All three saved                       |
| `next`  | Button after a save, while one accident is not saved. It opens the first one like that                                                                                                                           | 下一場                   | Next                                  |
| `lost`  | A file of the game does not arrive                                                                                                                                                                               | 小鎮沒有送到             | The town did not arrive               |
| `again` | On the button below `lost`                                                                                                                                                                                       | 再試一次                 | Try again                             |
| `fail`  | The browser cannot draw                                                                                                                                                                                          | 這個瀏覽器畫不出小鎮     | This browser could not draw the town  |

`name`, `turn` and `pick` are for a newcomer, and so is `take` at an ending. None of these comes back once an accident is saved. `take` before the ending is for everyone, because a player who turns back and sees the screw still in the town has to know the way out. It never shows in a run that saved the town, and any touch that moves time takes it away.

`use`, `miss` and `late` answer a touch that did nothing. `miss` is for a screw that was carried away from its place and let go beside every hole. A finger that slides off a part without the screw has changed its mind, and hears nothing. The three stay until time moves, or until the next press on the town or the screw.

### Endings

The line comes from the part and the result, never from the number of the accident. So a new accident needs no new words unless it has a new kind of ending.

| Key            | 中文                     | English                                   |
| -------------- | ------------------------ | ----------------------------------------- |
| `tram.tram`    | 沒撞，可是電車到不了站   | No crash, but the tram never came.        |
| `tram.crash`   | 太晚了，麵粉車撞上來     | Too late. The flour cart hit it.          |
| `flour.flour`  | 沒撞，可是今天沒麵包     | No crash, but no bread today.             |
| `flour.crash`  | 停在電車的路上，被撞了   | It stopped in the tram's way.             |
| `flour.boat`   | 麵粉車擋著，吊車不敢動   | The cart stood in the crane's way.        |
| `boat.boat`    | 沒撞，可是燈塔等不到木箱 | No crash, but the crate never came.       |
| `boat.crash`   | 橋放下來，壓到船了       | The bridge came down on the boat.         |
| `bridge.tram`  | 橋沒放平，電車還在等     | The bridge is not flat. The tram waits.   |
| `bridge.crash` | 橋不夠高，船撞上去了     | The bridge was too low for the boat.      |
| `crane.boat`   | 木箱沒放下，船還在等     | The crate never landed. The boat waits.   |
| `crane.crash`  | 麵粉車撞上吊著的木箱     | The cart hit the hanging crate.           |
| `mill.flour`   | 麵粉沒掉下來，車還在等   | No flour fell. The cart still waits.      |
| `same.never`   | 跟{零件}沒關係           | The {part} had nothing to do with it.     |
| `same.moment`  | 這一刻沒用，照樣撞       | Not at this moment. Same crash.           |
| `saved.bridge` | 橋不再升起，大家都到了   | The bridge stayed flat. Everyone arrived. |
| `saved.flour`  | 它的事做完了，大家都到了 | Its job was done. Everyone arrived.       |
| `saved.signal` | 先去麵包店，大家都到了   | Bakery first. Everyone arrived.           |

`same.never` is for a part that changes nothing at any moment of this accident. It clears a suspect. `same.moment` is for a part that does change something at another moment, for better or for worse.

### Parts

| Id     | 中文   | English    |
| ------ | ------ | ---------- |
| tram   | 電車   | tram       |
| flour  | 麵粉車 | flour cart |
| boat   | 小船   | boat       |
| bridge | 橋     | bridge     |
| crane  | 吊車   | crane      |
| mill   | 風車   | mill       |
| signal | 號誌   | signal     |

The language follows the browser: Chinese for any `zh`, English for the rest. A button changes it, and the choice is kept. `?lang=` in the address, with `en`, `zh` or `zh-TW`, goes before both. The button writes the new language there, so a reload and a site that hosts the game agree with it.

## Where things sit on the page

| Window                             | View       | Words and buttons                                                                                                                                                                                   |
| ---------------------------------- | ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Taller than wide                   | `phone`    | Buttons in y 0 to 44, the words in one line in y 44 to 64                                                                                                                                           |
| Wider than tall, under 500 px high | `sideways` | The top right corner: the buttons 264 x 44 px with the link to the notices left of them, and the words below them, 234 px wide and down to y 100. The words take a row for each phrase, two at most |
| Wider than tall, the rest          | `desktop`  | The same corner                                                                                                                                                                                     |

- The buttons are `1` `2` `3`, the looks, `中/EN` and sound, each 44 px or more. All three accidents are open from the start. The one on screen is marked, and a saved one shows a screw head.
- **Notices**, 授權 in Chinese, is a link to the licences of the code by others. It opens in a new tab, so the try stays.
- **A site that hosts the game may lay a bar over the top of the page.** It gives the bar's height in the CSS value `--bar`, and the canvas, the buttons and the words all begin below it. A look counts from the corner of its canvas and knows nothing of the bar.
- **When the town does not arrive** the page says so and offers a button that loads it again. That holds for the models, for the look's code and for the page's own code. A browser that cannot draw gets `fail` and no button, because a second try would change nothing.
- **Next** takes the empty place of the screw on the table, because the screw is in the town at that moment.
- The name of a lit part sits above the finger and never leaves the screen.

## Looks

| Place | Folder           | 中文     | English        |
| ----- | ---------------- | -------- | -------------- |
| 1     | `white-paper`    | 白紙     | White paper    |
| 2     | `night-lanterns` | 夜燈     | Night lanterns |
|       | `tin`            | 鐵皮玩具 | Tin toy        |

A new visitor sees the first one. `?look=<folder>` in the address goes before the player's own choice, and the choice goes before the first look. The tin toy has no place in the row and opens only by its address, because on a slowed phone it is ready after 6.4 s and the limit is 5 s. A visit that chose it earlier gets the first look.

- **The palette button turns the row of buttons into two names.** Each stands on a card in the colour of its look, and the one on the page has a frame. So the names cover nothing that the buttons do not cover already. A tap on a name, a touch anywhere else, or Escape brings the buttons back.
- **The try goes on.** The other look gets ready on a canvas of its own while the town still plays in the old one. Then it fades in at the same moment of the same run, with the same screw. The palette breathes until then. While the files are turned into a town, the page can stop for a moment.
- **It never changes under a finger.** While one turns the dial or carries the screw, the new look waits until it lifts.
- **Only a look that somebody asks for is downloaded.** The names and colours of all of them are in the page.
- **The last wish counts.** If a look does not arrive, the old one stays and the names come back, so the player can try again.
- **The choice is kept,** and an address with `?look=` in it is changed to match.

## Sound

Made by code, no files. The sound starts when the first touch ends, because a phone allows none before that. The page opens the loudspeaker while the town loads, because that stops the page for up to 0.2 s, and at the end of a touch it cost a frame that everybody saw. One button turns the sound off.

| Sound                        | When                                 | What it is                                                                     |
| ---------------------------- | ------------------------------------ | ------------------------------------------------------------------------------ |
| `purr`                       | The town runs                        | Quiet clockwork. Its pitch follows the speed                                   |
| `tick`                       | The dial passes half a second        | A small click, lower on the way back                                           |
| `clack`                      | The signal passes its middle         | A point lever                                                                  |
| `strain`                     | A part is held while time moves      | Dry ticks                                                                      |
| `drive`                      | The screw goes in                    | Three clicks and a thud                                                        |
| `out`                        | The screw comes out                  | The three clicks, going up                                                     |
| `tink`                       | Too late, or a screw that missed     | One thin note                                                                  |
| `crash`                      | A crash                              | A tin clang. The purr stops                                                    |
| `past`                       | The old crash moment passes safely   | One soft click                                                                 |
| `station`, `bakery`, `light` | That job is done while the town runs | Three bells, the three notes of one chord                                      |
| `end`                        | An ending without a crash            | The three bells again. A save rings them together. A job undone leaves its gap |

A turn of the dial rings no bells. The play code only names the sound, and the page makes it. The words say everything that the sounds say.

## Reduced motion

The page opens at rest on the crash, with the ring, the red mark and `turn` already there. The hand never moves by itself. The screw goes in at once. Nothing shakes or blinks: a held part and a dark building get a still sign instead. The town still runs after a screw, because that is the game, and the hub stops it.

## Saving

The page keeps one entry in `localStorage`, under `one-screw`:

```json
{ "saved": ["the second lift"], "language": "zh", "sound": true, "look": "night-lanterns" }
```

- An accident is saved when the hand reaches the last moment of a run where everyone arrived.
- The page opens at the first accident that is not saved, or at the first one when all are.
- It keeps no half-played run. A reload starts the accident again.
- A missing, broken or refused entry counts as empty. The game never fails because of it.

## What a look must offer

A look draws and measures. It decides nothing, writes no words, makes no sound and keeps no time. The whole interface is one file, [`src/play/look.ts`](../src/play/look.ts): a `Look` is what the page calls, and a `Shown` is everything there is to draw.

Each look has one file that exports `openLook(canvas, layout): Promise<Look>`. It is ready when its models are loaded and everything has been drawn once. A thing that is first drawn in the middle of a game stops it for up to a second, because its shader programs are built then. `npm run play` names each program that comes late. A look is a folder beside `src/play/`, and `?look=<folder>` in the address opens it. [Looks](#looks) says which one opens without it. The script at the top of `index.html` decides that before any code is there, and `src/page/pick-look.ts` opens it.

- **`first.json` beside `look.ts`** says what the page needs before the look itself has arrived. `place` is its place in the row of names, and 1 is for a new visitor. A look without a place opens only by its address. `name` is what the player reads. `colour` is the page's background and theme colour. `ink` is `dark` or `light`, for the letters on it. `early` names the files to fetch at once, and may be empty.
- **The loading bar counts only files that come through `fetch`,** as models do. A picture that comes as an `<img>` is not in it. When the last byte is there the bar stands at four fifths. It breathes all the time, and it goes when the town is built.
- **Two pixels for each CSS pixel are enough.** [What was decided](#what-was-decided-and-why) says why.
- **Only the change of `second` counts.** So a look may turn the hand, or turn the face under a still hand.
- **`turned`** goes from 0, where the screw touches the part, to 1, where it is home.
- **Keep free:** in a tall window the top 64 px, in a wide one the top right 340 x 44 px and 234 x 100 px. The dial and the screw need a place outside the town, and the screw's place must take a 44 px button.
- **The dial** needs a radius of 70 px or more on a phone, so the hub is a target of 44 px or more. It may be only a part of the round. The scripts put their finger down and to the left of its middle, 206 degrees clockwise from the top at 0.75 of its radius, so the dial has to be open there.
- **`holesOf` in `town/holes.ts` says where each screw hole is.** The bridge has its hole in a post, because in the open frame it came within a pixel of the tram's.
- **The holes of signal and crane decide whether accident 3 can be played by touch.** The signal's is 1.0 up its mast and the crane's 0.45 up its cabin. So signal, crane, mill and flour cart are 40 px apart or more on the phone at every moment before a crash, and 43 px sideways. At the foot of the mast, the signal's hole would come within 18 px of the flour cart sideways. White paper has holes of its own, on brackets that a finger can find, and keeps the same distances.
- A look with its own cameras must hold in `npm run camera`, and pass check 11 below.

## Where the code goes

| Folder                                    | What it holds                                                                              | It may import                                                                                      |
| ----------------------------------------- | ------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------- |
| `src/rules/`                              | The town's rules, as they are                                                              | Nothing outside                                                                                    |
| `src/play/`                               | States, touches, picking, speed, endings, the two signs, words, names of sounds, `look.ts` | `src/rules/`, `town/`                                                                              |
| `src/page/`                               | Pointer, keys, buttons, the line of words, sound, saving, the frame loop                   | `src/play/`, `town/` and the look                                                                  |
| `src/tin/`                                | The tin toy, behind `openLook`                                                             | `src/play/look.ts`, the ids in `src/rules/town.ts`, `town/`, the light it was baked with, three.js |
| `src/white-paper/`, `src/night-lanterns/` | The other two looks, behind `openLook`                                                     | `src/play/look.ts`, the ids in `src/rules/town.ts`, `town/`, three.js                              |

`src/play/` has one state and one function that takes the state and an event and returns the next state. Time comes in as an event, "so many real seconds have passed". It never asks for the time, for chance or for the screen, so Node can play a whole game.

## Checks

### In Node, with `npm test`

1. **The endings.** For every part at every tick of every accident, the result and the line are the ones in [What each part does](#what-each-part-does). The windows in the test are the windows on this page.
2. **The words.** Every one of the 11,690 screws gets exactly one line, in both languages, and no line is left over.
3. **The nearly flat bridge.** The screw moves only for the bridge, by 5 ticks at most. Every bridge screw from 5.90 to 7.70 in accident 1 saves the town.
4. **The speed.** Every screw shows its ending within 12 s real after it is in, and each crash and arrival passes at speed 1 or slower.
5. **The signs.** The way and the strain hold at the times in [Seeing why](#seeing-why).
6. **No broken state.** 10,000 lists of random touches from a fixed seed: the hand stays inside the run, there is one screw, and every state can be left.
7. **The same touches give the same game.** One list of events, played twice, gives the same list of `Shown`.
8. **A look that draws nothing.** A `Look` of a few lines, without three.js, plays all three accidents to a save. This proves that a look can be changed.
9. **Clean borders.** No file in `src/rules/` or `src/play/` imports three.js, `src/page/` or a look, or uses `window`, `document`, `Date`, `performance` or `Math.random`.
10. **Saving.** A broken entry, an unknown accident and a refused write each start an empty game.
11. **A finger that misses.** 16 px off the hole in 16 directions still picks the right part, at every moment before a crash, at 390 x 844, 390 x 664, 844 x 390 and 1280 x 800, and in the same windows with a host's bar of 44 px. The one exception is tram against bridge while the tram is under it.

### In a hidden browser, with `npm run play`

It builds the page, plays it and saves pictures into `pictures/`. `node tools/play.ts <folder> --only dial,words --quick` runs a part of it on the page as it was last built. `npm run play look=<folder>` plays another look than the first one.

The page writes its state on the root element as `data-state`, `data-accident`, `data-line` and `data-rests`, so a script waits for a fact and not for a time.

12. **Play it through.** A script saves all three accidents by touch at 390 x 844, 390 x 664 and 844 x 390, by mouse at 1280 x 800, and by keys alone. In each accident it first gets three different endings that are not good, and takes the screw back with one tap after each.
13. **The same as Node.** Each ending in check 12 has the line and the last second that Node gives for the same screw.
14. **The first minute.** With no touch at all, `turn` shows within 6 s real after the page is ready. The first touch on a part gives `late`.
15. **The dial.** A straight drag through the middle never moves time by more than 0.5 s in one step. Tapping parts, screw and hub does what the table says.
16. **The words fit.** Every line in both languages stays inside its place at all four sizes, on one line in a tall window. Buttons are 44 px or more, and none covers a hole, the dial, a word or the town, also with the row of looks open, in both languages.
17. **Sound.** Nothing sounds before the first touch, and the loudspeaker is opened before it. Once that touch ends the dial ticks, and with the sound off nothing sounds.
18. **Reduced motion.** Two pictures of the opened page, one second apart, are the same.
19. **Reload.** Saved accidents, language and sound come back. The look is in check 25.
20. **Weight and speed.** 3 MB or less in all, playable within 5 s at 10 Mbit/s. On the phone, sideways and on the desktop, no frame takes more than 50 ms while the dial turns, the first touch of the page included, or while a run plays. 95% of them take 25 ms or less on the dial and 17 ms or less in a run. Other work on the PC makes a page slower and never faster, so the best of three starts and of up to six runs counts. On a PC that is busy all the time this check can still fail, and an empty page fails there too. Then run `--only weight` again.
21. **Quiet.** No error, no warning, no request to any other address, and no shader program that is built after the start.
22. **First colours.** Before the first picture the page has the background and theme colour of its look, and fetches early only the files of that look. The look takes those files before it makes its renderer.
23. **The bar.** It fills as the files arrive, never goes back, and is gone when the town is there.
24. **Two fingers.** A pinch makes the page larger and smaller again, also one that starts on the buttons. While a finger turns the dial or carries the screw, a second finger does not zoom. The last step, a page with nothing but the dial in it, runs only with the tin toy, because it needs a round dial with free table under it.
25. **Looks.** In the middle of a try the look changes by touch, and accident, second, screw and run stay the same. The try can then be saved in the new look. Nothing of another look is downloaded before it is chosen. The choice survives a reload, `?look=` goes before it, the tin toy opens only that way, a finger on the dial holds the change back, the last wish counts, and a look that does not arrive leaves the old one.
26. **A screw that misses.** Carried and let go beside every hole it goes back with `miss`. A good drop and a screw that is put back do not show it.
27. **Under a host's bar.** With a bar of 44 px above the game every link in the bar can be hit, the canvas fills the rest of the window, and the first accident is saved by touch at all four sizes.
28. **The language in the address.** `?lang=` goes before the choice of an earlier visit, and that before the browser. The button changes both.
29. **A town that does not arrive.** With the models, the look's code or all code cut off, the page says so in both languages, and its button loads the game. A browser without WebGL gets `fail` and no button.

Every picture that a script saves gets looked at. A check cannot see that a thing is ugly.

Measured with the tin toy in a hidden browser on a busy PC: 2.28 MB in all, playable after 3.8 s, 95% of the frames within 17 ms, the slowest 33 ms. With the processor slowed four times it is playable after about 6 s, which is over the limit of 5 s. In a run, half of the frames then take 17 ms while the PC is calm and 50 ms while it is busy. So a weak phone is on the edge, and only a real one can tell.

### What only a person can say

- Whether somebody who has never seen the code can say in one sentence, after each save, why it worked. If it cannot, make the way and the strain stronger. Do not add words.
- Whether one thumb on a real phone finds the signal in accident 3. If it does not, a round magnifier above the finger comes next.
- Whether the speed of 2.5 looks charming or rushed.

## What was decided, and why

| Decision                             | Why                                                                                                                                                                                                                                                                                                                                      |
| ------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The second lift comes first          | Its answer is large and has 88 px of free space around it. A wrong moment in the right part gives a line that points to the right one. The low crate is shorter, but its answer is a thin post at the back, so it comes last                                                                                                             |
| The town opens running               | A town that stands still looks like a picture. The first crash shows the problem without a word                                                                                                                                                                                                                                          |
| Lift to place, no confirm            | One tap undoes it                                                                                                                                                                                                                                                                                                                        |
| A line for each part and result      | Almost half of all screws change nothing. "It had nothing to do with it" turns those into a step forward                                                                                                                                                                                                                                 |
| The signs are true in every accident | A sign that shows up only near the answer would play the game for the player                                                                                                                                                                                                                                                             |
| Two pixels for each CSS pixel        | At three, a phone draws 2.25 times as many pixels, and side by side the pictures look the same. With the processor slowed four times the frames were the same at both, because the pixels are not its work. The graphics chip of this PC took 0 to 15% less time at two. A weak chip and its memory gain more, but no phone was measured |
| Two fingers zoom the page            | Some people need the zoom to read the lines. So it works everywhere, and stops only while a finger turns the dial or carries the screw                                                                                                                                                                                                   |
| Play and look share one interface    | There are three looks, and a player can change them in the middle of a try without a word to the play code                                                                                                                                                                                                                               |

Left out of the first version, on purpose:

- **A row of all seven parts to fill, with a tune at the end.** It asks people to collect bad endings and takes 44 px from the town. The buildings and the lines already say what a screw did.
- **A link that shows a friend your accident.** Nice, but the game must be good first. A run is only an accident, a part and a tick, so it can be added without a change to what is here.
- **Marks for moments already tried, a tap that throws the hand across the dial, a tap on the wind-up key.** Each adds a rule, and none is needed to win.
- **Shaking the screen and the phone.** The two toys jump, the tin clangs, and that is enough.
- **Stars, scores, a clock.** Nothing here gets better by being fast.
