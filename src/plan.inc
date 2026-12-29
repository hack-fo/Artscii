; Your own plan: nasm -DSONG -DPLAN="'plan.inc'"
; shape, bars (1 to 255), its first colour + 16 * its second one (that of the room, too). After the last line it begins again,
; unless less than a bar is left; the end of the song ends it.
; Two cubes in a row: it turns while the first one lasts, and is whole when the second one begins.
; Shapes: WHIRL CUBE KNOT1 TOWER COLUMNS TUBE SPIKES: the song says which of its kind, how thick, how many. KIND+0 to KIND+35:
; always this line of forms.inc. Colours: ORANGE PINK YELLOW WHITE BLUE GREEN VIOLET, or those of the song: FIRST SECOND THIRD
        ACT     WHIRL,  16, ORANGE+16*VIOLET    ; (the cubes have all colours: only that of the room counts)
        ACT     SPIKES, 24, PINK+16*VIOLET
        ACT     CUBE,   16, VIOLET+16*BLUE
        ACT     CUBE,   24, VIOLET+16*BLUE
        ACT     TUBE,   32, BLUE+16*PINK
        ACT     COLUMNS,16, VIOLET+16*BLUE
