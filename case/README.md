# The case

A chubby cat with ears, a heart-shaped speaker grille and a curly tail. It leans back 12° so the face
looks up at you. USB-C comes out of the left side, through a tunnel wide enough for plugs with a chunky grip (up to
about 9.5 × 13.5 mm). The board's side buttons are covered.

![the parts](images/exploded.jpg) ![from behind](images/back.jpg)

It fits the **non-touch** Waveshare ESP32-C6-LCD-1.69. The touch version has a thicker display.

## Print

Open `stl/dora_case.3mf` (both parts, side by side) or the single STLs. 0.2 mm layers, no supports, PETG or PLA. Both
parts are already turned the right way:

- `face.stl`: front side down.
- `body.stl`: the flat, open side down, tail up.
- `inlays.stl`: the inner ears, only for a printer with a second colour. Load it together with `face.stl`
  as one object. With one colour leave it out: they are shallow recesses that you can paint.

Print with 0.2 mm layers or finer fractions of it (0.1): the depth of the face decides how much room the board has, and
other heights may round it down.

## Assemble

You need 4 M3 heat-set inserts (5 mm across, up to 5 mm long but I used 4mm long ones) and 4 M3×8 screws.

1. Melt the inserts into the 4 holes in the face's rim (about 210 °C for PLA, 240 °C for PETG). Let them sink in slowly
   and stop when they are flush. The shallow ring around each hole catches the plastic they push up.
2. Stick the speaker, sound side to the front, into the pocket behind the heart grille, its cable out to the left (the
   USB-C side) through the notch.
3. Flash the board before you close the case, because the BOOT button is covered afterwards. (You can flash again
   through USB-C at any time.)
4. Lay the board face down into the face: glass into the window, USB-C on the left.
5. Plug the speaker into the board and tuck its cable into the channel on the left.
6. Put the body on and screw it shut from the back. The screws line the halves up.

The 4 posts in the body stop 0.5 mm short of the board on purpose: pressure on the board turns this display off. If the
screen goes dark when you tighten the screws, something still presses on it: check for a trapped cable, and file the
posts' tips a little. If the board rattles, put a bit of **soft** foam tape on them.

## Change it

`case.py` makes all the files: `pip install manifold3d numpy` (in a virtual environment, if pip refuses), then
`python case/case.py`. The measurements are at the top. The ones you may have to change:

| Name | What | Value |
|---|---|---|
| `STACK` | front of the glass to the back of the PCB, at the mounting holes | 5.5 |
| `PARTS_H` | height of the tallest part on the back of the PCB | 2.4 |
| `GLASS_TOP_GAP` | the board's top edge to the glass's top edge, USB-C on the left | 0.5 |
| `SPK_W`, `SPK_H` | the speaker's outline | 15, 11 |
| `INSERT_D`, `INSERT_L`, `INSERT_OD` | your inserts: recommended hole, length (at most 5), outside diameter | 4.2, 4.0, 5.0 |
| `LAYER` | your layer height | 0.2 |
