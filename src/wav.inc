; ------------------------------------------------------------------------------------------------ which kind of file, WAV (nasm -DSONG)
; The file at FILE, whatever it is called, becomes sound at PCM: left and right in turn, 16 bits each. r15 = its end,
; = PCM if there is nothing in it for us

; ecx bytes of sound at rsi, rdi: what "fmt " says about them, r8 = the end of the file
samples: mov    ebp,r8d                 ; ebp = bytes of sound: not more than there are
        sub     ebp,esi
        lea     eax,[rcx-1]             ; (0: a recording that was cut off, all there is)
        cmp     ebp,eax
        cmova   ebp,ecx
        mov     eax,[rdi]
        cmp     al,0FEh
        jne     .kind
        mov     eax,[rdi+24]
.kind:  mov     ebx,[rdi+4]
        mov     [vRate],ebx
        movzx   ebx,word [rdi+12]       ; ebx = bytes a moment
        movzx   ecx,byte [rdi+14]
        add     ecx,7                   ; (12 bits stand in two bytes)
        shr     ecx,3                   ; rcx = bytes a sample
        jz      decode.none
        xor     edx,edx                 ; edx = from left to right
        cmp     ebx,ecx
        jb      decode.none
        cmovne  edx,ecx
        movzx   edi,ax
        cmp     edi,3                   ; 1: whole numbers, 3: floats
        je      .float
        dec     edi
        jnz     decode.none
.float: cmp     ecx,4
        ja      decode.none
        pop     rax
.moment: sub    ebp,ebx
        jb      .end
        cmp     r15d,PCM+PCMMAX
        jae     .end
        push    rsi
.side:  mov     eax,[rsi+rcx-4]         ; the upper 16 bits count
        test    edi,edi
        jz      .whole
        add     eax,15<<23              ; a float times 32768
        vmovd   xmm0,eax
        vcvtps2dq xmm0,xmm0
        vpackssdw xmm0,xmm0,xmm0
        vmovd   eax,xmm0
        jmp     .put
.whole: shr     eax,16
        cmp     cl,1
        jne     .put
        mov     al,0                    ; 8 bits have no sign
        xor     ah,128
.put:   mov     [r15],ax
        add     esi,edx
        add     r15d,2
        test    r15b,2
        jnz     .side
        pop     rsi
        add     esi,ebx
        jmp     .moment
.end:   ret

decode: mov     r15d,PCM
        mov     esi,FILE
        mov     r8d,[vEnd]
        shr     r8d,3                   ; r8 = the end of the file
.which: mov     eax,[rsi]
        cmp     eax,'fLaC'
        je      flac
        cmp     eax,'RIFF'
        je      .wav
        shl     eax,8
        cmp     eax,'ID3'<<8            ; names and pictures: behind them is the sound
        jne     mp3
        movbe   eax,[rsi+6]             ; 4 x 7 bits
        mov     ecx,7F7F7F7Fh
        pext    eax,eax,ecx
        lea     esi,[rsi+rax+10]
        jmp     .which

; a row of boxes: name, size, content. "fmt " says what is in "data"
.wav:   push    rsi
        mov     edi,esi
        add     esi,12
.box:   mov     eax,[rsi]
        mov     ecx,[rsi+4]
        add     esi,8
        cmp     eax,'data'
        je      samples
        cmp     eax,'fmt '
        jne     .skip
        mov     edi,esi
.skip:  inc     ecx
        and     ecx,-2
        add     rsi,rcx
        cmp     rsi,r8
        jb      .box
.none:  pop     rsi                     ; maybe there is an MP3 in it
