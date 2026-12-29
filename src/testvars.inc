        alignb 16
tSize:  resd 2
tShots: resd 1
tBench: resd 1
tWindow: resd 1
tN:     resd 1
tPart:  resd 1
        resd 1
tWav:   resq 1
tTime:  resq 64
tName:  resq 64
tQ:     resq 8
tFreq:  resq 1
tPic:   resd 2
tBest:  resq 4*640
tFile:  resq 1
tBmp:   resb 64
tNow:   resq 1
tBegin: resq 1
tLimit: resq 1
tRounds: resd 1
tFrom:  resq 1
tFps:   resq 1
tFilm:  resd 1
tScene: resd 1
tOne:   resd 1
%ifdef SONG
tSay:   resd 1
tMine:  resd 1
tMines: resd 1
tStep2: resd 1
tPcm:   resq 1
tNotes: resq 1
tSteps: resq 5
tArgs:  resb 2048
tFrame: resb 65536*8+64
%endif
