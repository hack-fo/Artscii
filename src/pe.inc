; The header of a Windows program, written by hand but with nothing odd in it:
; two sections, one that may be read and run, one that may be read and written and takes no room in the file.
section head start=0 vstart=BASE align=1
        db      "MZ",0,0                ; the old DOS header: Windows only looks at these two letters
wavHead db      "RIFF"                  ; and between them and the next number there is room for the start of a wav file
        dd      PCMSIZE+36
        db      "WAVEfmt "
        dd      16
        dw      1,2
        dd      RATE,RATE*4
        dw      4,16
        db      "data"
        dd      PCMSIZE
sFont   db      "Consolas",0
        times   60-($-$$) db 0
        dd      PE-BASE                 ; where the new header is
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
        dd      13                      ; so many entries follow:
        dq      0                       ; no exports,
        dd      IMPORTS-BASE,IMPEND-IMPORTS     ; imports,
        times   10 dq 0                 ; ten things we do not have,
        dd      CODE,IATEND-CODESTART   ; and the table of functions, so that Windows knows where it has to write
SECTS:  db      ".text",0,0,0
        dd      BSS-CODE,CODE,ENDCODE-CODESTART,200h,0,0,0
        dd      60000020h
        db      ".bss",0,0,0,0
        dd      ENDMEM-vars,BSS,0,0,0,0,0
        dd      0C0000080h
; the header fills 512 bytes in any case, so a table lives in the rest of it
%ifdef SONG
%include "ears.inc"
%else
%include "band.inc"
%endif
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
WP      equ     CODESTART+128           ; in the main program rbp points here
        DLL     user32,SetProcessDPIAware,CreateWindowExA,GetClientRect,GetDC,ShowCursor,PeekMessageA
        DLL     gdi32,CreateDIBSection,CreateCompatibleDC,SelectObject,CreateFontA,TextOutA,BitBlt
        DLL     winmm,PlaySoundA
        DLL     dwmapi,DwmFlush
%define KERNEL  QueueUserWorkItem,ExitProcess,GetSystemTimePreciseAsFileTime
%ifdef SONG
%xdefine KERNEL KERNEL,GetCommandLineA,_lopen,_lread,FatalAppExitA,SetThreadExecutionState
%elifdef TEST
%xdefine KERNEL KERNEL,GetCommandLineA
%endif
%ifdef TEST
%xdefine KERNEL KERNEL,QueryPerformanceCounter,QueryPerformanceFrequency
%endif
        DLL     kernel32,KERNEL
%ifdef TEST
        DLL     msvcrt,strtok,atof,sscanf,printf,fopen,fwrite,fclose
%endif
IATEND:                                 ; every list before here: real Windows opens only these pages while it fills them in
%include "data.inc"
