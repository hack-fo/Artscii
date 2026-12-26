; The header of a Windows program, written by hand but with nothing odd in it:
; two sections, one that may be read and run, one that may be read and written and takes no room in the file.
section head start=0 vstart=BASE align=1
        db      "MZ"                    ; the old DOS header: Windows only looks at these two letters
        times   58 db 0
        dd      PE-BASE                 ; and at this number
PE:     db      "PE",0,0
        dw      8664h                   ; for 64 bit Intel and AMD
        dw      2                       ; sections
        dd      0,0,0
        dw      SECTS-OPT
        dw      3                       ; can run, knows no relocations, all pointers below 2 GB
OPT:    dw      20Bh
        dw      0
        dd      ENDCODE-CODESTART,0,0
        dd      start-BASE
        dd      CODE
        dq      BASE
        dd      1000h,200h              ; how sections are aligned in memory and in the file
        dw      6,0,0,0,6,0             ; Windows Vista or later
        dd      0
        dd      (ENDMEM-vars+BSS+0FFFh) & ~0FFFh
        dd      200h
        dd      0
%ifdef TEST
        dw      3                       ; the test program writes to the console
%else
        dw      2                       ; a program with a window
%endif
        dw      8100h                   ; data can not be run as code
        dq      100000h,1000h,100000h,1000h
        dd      0
        dd      16
        dq      0                       ; no exports
        dd      IMPORTS-BASE,IMPEND-IMPORTS
        times   14 dq 0
SECTS:  db      ".text",0,0,0
        dd      BSS-CODE,CODE,ENDCODE-CODESTART,200h,0,0,0
        dd      60000020h
        db      ".bss",0,0,0,0
        dd      ENDMEM-vars,BSS,0,0,0,0,0
        dd      0C0000080h
; the header fills 512 bytes in any case, so small data that is only read lives in the rest of it
sStatic db      "static",0
sFont   db      "Consolas",0
wavHead db      "RIFF"
        dd      CHUNK*CHUNKS*4+36
        db      "WAVEfmt "
        dd      16
        dw      1,2
        dd      RATE,RATE*4
        dw      4,16
        db      "data"
        dd      CHUNK*CHUNKS*4
HEADEND:
        times   200h-($-$$) db 0

section code start=200h vstart=BASE+CODE align=1
CODESTART:
; ------------------------------------------------------------------------------------------------ functions of Windows
%macro  DLL 2-*                         ; the table that Windows fills with addresses, one list for each library
iat_%1:
%rep    %0-1
%rotate 1
%1:     dq      n_%1-BASE
%endrep
        dq      0
%endmacro
        DLL     user32,SetProcessDPIAware,CreateWindowExA,GetClientRect,GetDC,ShowCursor,PeekMessageA
        DLL     gdi32,CreateDIBSection,CreateCompatibleDC,SelectObject,CreateFontA,TextOutA,BitBlt
%ifdef TEST
        DLL     kernel32,QueueUserWorkItem,ExitProcess,GetSystemTimePreciseAsFileTime,GetCommandLineA,QueryPerformanceCounter,QueryPerformanceFrequency
%else
        DLL     kernel32,QueueUserWorkItem,ExitProcess,GetSystemTimePreciseAsFileTime
%endif
RP      equ     CODESTART+128           ; rbp points here: functions before it, numbers after it, all with short addresses
        DLL     winmm,PlaySoundA
        DLL     dwmapi,DwmFlush
