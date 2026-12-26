# Fonts

The font files are in `engine/fonts/`. They are not covered by the licence of the code. Each one has its own licence, and the full text is in this folder.
We did not change any of them.

| File | Family, version | Made by | Licence | Used for |
|---|---|---|---|---|
| `DejaVuSansMono-Bold.ttf` | DejaVu Sans Mono Bold 2.37 | Bitstream, DejaVu fonts team | Bitstream Vera licence, DejaVu changes are public domain: [DejaVuSansMono.txt](DejaVuSansMono.txt) | all the characters of the ASCII picture, small lines |
| `LilitaOne-Regular.ttf` | Lilita One 1.002 | Juan Montoreano | SIL OFL 1.1: [LilitaOne.txt](LilitaOne.txt) | words of the one-minute rave promos and of one Christmas greeting |
| `PaytoneOne-Regular.ttf` | Paytone One 1.002 | Vernon Adams | SIL OFL 1.1: [PaytoneOne.txt](PaytoneOne.txt) | greeting "Happy 2027!" |
| `TitanOne-Regular.ttf` | Titan One 1.001 | Rodrigo Fuenzalida | SIL OFL 1.1: [TitanOne.txt](TitanOne.txt) | greeting "Happy 2027!" |
| `AlfaSlabOne-Regular.ttf` | Alfa Slab One 2.000 | JM Solé | SIL OFL 1.1: [AlfaSlabOne.txt](AlfaSlabOne.txt) | words in the Christmas scenes |
| `BerkshireSwash-Regular.ttf` | Berkshire Swash 1.001 | Astigmatic | SIL OFL 1.1: [BerkshireSwash.txt](BerkshireSwash.txt) | words in the Christmas scenes |
| `Lobster-Regular.ttf` | Lobster 2.100 | Pablo Impallari, Impallari Type | SIL OFL 1.1: [Lobster.txt](Lobster.txt) | words in the Christmas scenes |
| `Pacifico-Regular.ttf` | Pacifico 3.001 | Vernon Adams and others | SIL OFL 1.1: [Pacifico.txt](Pacifico.txt) | words in the Christmas scenes |

Where the files come from:

- The seven OFL fonts are byte for byte the files of [github.com/google/fonts](https://github.com/google/fonts) (folder `ofl/`), checked on 26 December 2026. The licence texts are from the same place.
- DejaVu Sans Mono Bold is byte for byte the file of the Ubuntu 24.04 package `fonts-dejavu-mono` 2.37-8. It is built from the same version 2.37 as the download on [dejavu-fonts.github.io](https://dejavu-fonts.github.io/), but the two files are not identical. The licence text is from the official 2.37 release.

If you change one of the OFL fonts, read point 3 of its licence first: most of them have a reserved name, and a changed font must get another name.

The graffiti letters of the short promos are not a font file. They are drawn by our own code (`jola.py`).
