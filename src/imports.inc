; ------------------------------------------------------------------------------------------------ what we need from Windows
; Before every name there should be a two byte guess where the function is. A wrong guess does no harm,
; so the last two bytes of the name before it have to do.
%macro  NAMES 1-*
%rep    %0
n_%1    equ     $-2
        db      %str(%1),0
%rotate 1
%endrep
%endmacro
        dw      0
        NAMES   SetProcessDPIAware,CreateWindowExA,GetClientRect,GetDC,ShowCursor,PeekMessageA
        NAMES   CreateDIBSection,CreateCompatibleDC,SelectObject,CreateFontA,TextOutA,BitBlt
        NAMES   QueueUserWorkItem,ExitProcess,GetSystemTimePreciseAsFileTime,PlaySoundA,DwmFlush
%ifdef SONG
        NAMES   GetCommandLineA,_lopen,_lread,FatalAppExitA,SetThreadExecutionState
%elifdef TEST
        NAMES   GetCommandLineA
%endif
%ifdef TEST
        NAMES   QueryPerformanceCounter,QueryPerformanceFrequency
        NAMES   strtok,atof,sscanf,printf,fopen,fwrite,fclose
d_msvcrt db     "msvcrt.dll",0
%endif
d_user32 db     "user32.dll",0
d_gdi32 db      "gdi32.dll",0
d_kernel32 db   "kernel32.dll",0
d_winmm db      "winmm.dll",0
d_dwmapi db     "dwmapi.dll",0
IMPORTS:
%macro  LIB 1
        dd      0,0,0,d_%1-BASE,iat_%1-BASE
%endmacro
        LIB     user32
        LIB     gdi32
        LIB     kernel32
        LIB     winmm
        LIB     dwmapi
%ifdef TEST
        LIB     msvcrt
%endif
IMPEND  equ     $+20                    ; the list ends with an empty entry: the zeros after the end of the file do that
