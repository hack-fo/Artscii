; ------------------------------------------------------------------------------------------------ MP3 (nasm -DSONG)
; MPEG 1, 2 and 2.5, layer III (ISO 11172-3, 13818-3). The bits become 576 numbers a channel, their loudness; left and
; right are taken apart; 32 bands of 18 numbers each become 32 bands of 18 moments, and those become sound.
; Bits that are missing: silence. Checksums, free bit rates, layers I and II: not read.
; The tables of the standard: Huffman codes and widths of the bands are packed (mp3data.inc), all others are worked out here.
%define M(x)    rbp-MB+x
%macro  PUT 2                           ; a small number into a register
        push    %2
        pop     %1
%endmacro

cThird  dd      F(1.3333333)
c2304   dw      2304
cTwelve     dw      12
bTurn   dw      6000,5350,3300,1850,950,410,142,37,10000        ; how much two neighbouring bands leak into each other
; the window of the filter bank, 512 numbers in the standard: ten cosines, rounded (253 of its 257 different numbers are the
; same, four differ by 1/65536)
bWin    dd      F(8191.744140625),F(-16383.9833984375),F(16322.4365234375),F(-15389.935546875),F(11585.5927734375)
        dd      F(-5618.794921875),F(1418.368408203125),F(-126.63066864013672),F(0.07053285837173462),F(-0.059991516172885895)
bSpeed  dw      11025,12000,8000
; MPEG 1: bits of a scale in the lower and in the upper bands
bLen    db      00h,01h,02h,03h,30h,11h,12h,13h,21h,22h,23h,31h,32h,33h,42h,43h
%include "mp3data.inc"

; The next packed number (tools/mp3data.py writes them): rows of questions "is it this one?", each answered by an arithmetic
; decoder that counts how often the answer was no or yes under the same circumstances.
; ebx = first guess, edx = the number it may be like, ebp = which sort it is. ebx = the number
number: push    rdx
        lea     eax,[rbx+3]
        mov     r8d,ebp                 ; circumstances: how far from edx, first guess or not
        PUT     rcx,6
.near:  cmp     edx,eax
        adc     r8d,0
        inc     edx
        loop    .near
.fill:  test    r10d,r10d
        js      .full
        bt      [bPacked],esi
        adc     r11d,r11d
        inc     esi
        add     r10d,r10d
        jmp     .fill
.full:  lea     r8d,[SEEN+r8*8]
        mov     eax,[r8]
        inc     eax
        mov     ecx,[r8+4]
        lea     ecx,[rcx+rax+1]
        mul     r10d
        div     ecx
        pop     rdx
        cmp     r11d,eax
        jb      .no
        sub     r11d,eax
        sub     r10d,eax
        inc     dword [r8+4]
        ret
.no:    xchg    r10d,eax
        inc     dword [r8]
        inc     ebx
        or      ebp,8
        jmp     number

pow2:   fld     st0
        frndint
        fsub    st1,st0
        fxch
        f2xm1
        fld1
        faddp
        fscale
        fstp    st1
        ret

; the cosine of eax x pi / 2304
cosine: push    rax
        fild    dword [rsp]
        pop     rax
        fldpi
        fmulp
        fidiv   word [c2304]
        fcos
        ret

; ecx numbers from rsi on, r8 bytes apart, each times a row of 64 at rdx: added to the 64 at rdi
mix:    xor     eax,eax
.row:   vbroadcastss ymm0,[rsi]
        add     rsi,r8
.eight: vmovups ymm1,[rdi+rax]
        vfmadd231ps ymm1,ymm0,[rdx]
        vmovups [rdi+rax],ymm1
        sub     edx,-32
        add     al,32
        jnz     .eight
        loop    .row
        ret

; reads as many numbers as r8d has digits, the lowest first: a digit is the number of bits. They go to rdi
fields: mov     ecx,r8d
        and     ecx,15
        call    get
        stosd
        shr     r8d,4
        jnz     fields
        ret

; Is there a frame at rdi? eax = its first four bytes, edx = its length, or carry. r9d: those of the frame before it, if any
head:   movbe   eax,[rdi]
        test    r9d,r9d
        cmovz   r9d,eax
        mov     ecx,eax
        xor     ecx,r9d
        test    ecx,0FFFE0C00h          ; the same version, layer, rate
        jnz     .bad
        mov     ecx,eax
        shr     ecx,17
        and     ecx,7FF3h               ; eleven ones, layer III
        cmp     ecx,7FF1h
        jne     .bad
        mov     edx,eax
        shr     edx,12
        and     edx,15                  ; bits a second
        lea     ecx,[rdx-1]
        cmp     ecx,14
        jae     .bad
        bt      eax,19
        jnc     .slow
        lea     ecx,[rdx+3]             ; 8 10 12 14 16 20 24 28 32 40..
        mov     edx,ecx
        and     edx,3
        or      edx,4
        shr     ecx,2
        shl     edx,cl
        jmp     .size
.slow:  lea     ecx,[rdx+rdx-8]         ; 1 2 3 4 5 6 7 8 10 12 14 16 18 20
        cmp     edx,ecx
        cmovl   edx,ecx
.size:  imul    edx,edx,576000
        push    rax
        push    rdx
        call    rate
        movzx   edx,word [bSpeed+rax*2]
        shl     edx,cl
        mov     [vRate],edx
        xchg    ecx,edx
        pop     rax
        cdq
        div     ecx
        xchg    edx,eax
        pop     rax
        bt      eax,9
        adc     edx,0
        ret
.bad:   stc
        ret
; eax = which rate, ecx = how often it is doubled
rate:   mov     ecx,eax
        shr     ecx,19
        and     ecx,3
        inc     ecx
        shr     ecx,1
        shr     eax,10
        and     eax,3
        ret

rows:   PUT     r12,7
.row:   mov     r13d,r14d
        xor     edx,edx
        push    rdx
        mov     r9d,192
.band:  xor     ebx,ebx
        PUT     rbp,48
        call    number
        mov     edx,ebx
        test    bl,1
        jz      .up
        not     ebx
.up:    add     [rsp],ebx
        mov     eax,[rsp]
        stosd
        sub     r9d,eax
        dec     r13d
        jnz     .band
        pop     rax
        mov     eax,r9d
        stosd
        or      dil,127
        inc     edi
        dec     r12d
        jnz     .row
        ret

%include "wav.inc"
; ---- the whole file: rsi = where to begin, r8 = where it ends, r15 = where the sound goes. r15 = its end
mp3:    push    r8
        push    rsi
        ; the small tables, a number is mostly like the one before it. The trees: every code of 19 bits gets its answer.
        ; From 00.. to 11.., leaf by leaf: how long the code is, and which pair of those that are left, the largest x x x + y x y
        ; first
        xor     esi,esi
        xor     r11d,r11d
        PUT     r10,1
        mov     edi,SMALL
.small: xor     ebx,ebx
        PUT     rbp,64
        movzx   edx,byte [rdi-1]
        call    number
        xchg    eax,ebx
        stosb
        cmp     edi,SMALL+156
        jb      .small
        mov     edi,LOOK
.tree:  push    rdi
        mov     eax,edi
        shr     eax,20
        lea     eax,[SIDES-2*LOOKNR+rax*2]
        movzx   r13d,byte [rax]         ; largest x
        movzx   r14d,byte [rax+1]       ; largest y
        mov     edi,LIST
        mov     ebp,450
.far:   mov     ecx,r14d
.y:     mov     edx,r13d
.x:     mov     eax,ecx
        imul    eax,eax
        mov     ebx,edx
        imul    ebx,ebx
        add     eax,ebx
        cmp     eax,ebp
        jne     .other
        mov     eax,edx
        shl     eax,4
        add     eax,ecx
        stosb
.other: dec     edx
        jns     .x
        dec     ecx
        jns     .y
        dec     ebp
        jns     .far
        pop     rdi
        xor     r13d,r13d               ; the length before
        xor     r14d,r14d               ; the place before
.leaf:  mov     eax,edi                 ; no shorter than this place allows
        bts     eax,20
        tzcnt   ebx,eax
        neg     ebx
        add     ebx,20
        mov     edx,r13d
        xor     ebp,ebp
        call    number
        PUT     rbp,16
        cmp     ebx,r13d
        je      .same
        add     ebp,ebp
.same:  mov     r13d,ebx
        mov     edx,r14d
        xor     ebx,ebx
        call    number
        mov     r14d,ebx
        mov     ah,[LIST+rbx]
.out:   mov     cl,[LIST+1+rbx]
        mov     [LIST+rbx],cl
        inc     bl
        jnz     .out
        mov     al,r13b
        mov     ecx,80000h
        shrx    ecx,ecx,r13d
        rep stosw
        test    edi,0FFFFFh
        jnz     .leaf
        cmp     edi,LOOK+TREES*100000h
        jne     .tree
        ; the bands
        mov     edi,BANDS
        PUT     r14,21
        call    rows
        PUT     r14,12
        call    rows

        ; n to the power of 4/3, with + and -; 2 to the power of n/4
        mov     ebp,MB
        mov     ecx,8206
.power: push    rcx
        fld     dword [cThird]
        fild    dword [rsp]
        fyl2x
        call    pow2
        fst     dword [POWER+rcx*8]
        fchs
        fstp    dword [POWER+4+rcx*8]
        sub     dword [rsp],ZERO
        fild    dword [rsp]
        fmul    dword [cQuarter]
        fchs
        call    pow2
        fstp    dword [LOUD+rcx*4]
        pop     rax
        loop    .power
        PUT     rcx,7
.turn:  fild    word [bTurn+rcx*2]
        fild    word [bTurn+16]
        fpatan
        fsincos
        fstp    dword [M(mStay)+rcx*4]
        fstp    dword [M(mLeak)+rcx*4]
        dec     ecx
        jns     .turn
        ; the window
        inc     ecx
        mov     edi,WINDOW
.win:   fldz
        PUT     rdx,9
.term:  mov     eax,ecx
        imul    eax,edx
        imul    eax,eax,9
        call    cosine
        fmul    dword [bWin+rdx*4]
        faddp
        dec     edx
        jns     .term
        frndint
        test    cl,64
        jz      .plus
        fchs
.plus:  fstp    dword [rdi]
        scasd
        inc     ecx
        cmp     ch,2
        jb      .win
        ; from 18 numbers to 36 moments. Bits of ecx: 2 which kind of window, 5 number, 6 moment
        xor     ecx,ecx
.back:  mov     eax,ecx
        and     eax,63
        lea     ebx,[rax+rax+1]         ; angle of the window, in 1/72 of half a turn
        mov     eax,ecx
        shr     eax,6
        and     eax,31
        cmp     ch,24                   ; kind 3
        jae     .long
        cmp     ch,16
        jb      .long
        cdq                             ; three short ones
        PUT     rsi,3
        div     esi
        inc     edx
        imul    edx,edx,-36
        lea     ebx,[rbx+rbx*2]
        add     ebx,edx
.long:  lea     edx,[rax+rax+1]
        lea     eax,[rbx+18]
        imul    eax,edx
        shl     eax,5
        call    cosine
        xchg    ebx,eax
        cmp     ch,24                   ; from short to long: from long to short, turned round
        jb      .no3
        neg     eax
        add     eax,72
.no3:   test    ch,8
        jz      .no1
        cmp     eax,36
        jb      .no1
        lea     eax,[rax+rax*2-108]
        cmp     eax,36
        jge     .no1
        mov     al,36
.no1:   cmp     eax,72                  ; outside of the window: nothing
        jbe     .in
        xor     eax,eax
.in:    sub     eax,36
        shl     eax,5
        call    cosine
        fmulp
        fstp    dword [rdi]
        scasd
        inc     ecx
        cmp     ch,32
        jb      .back
        ; the cosines of the filter bank
        xor     ecx,ecx
.wave:  mov     eax,ecx
        and     eax,63
        add     eax,16
        mov     edx,ecx
        shr     edx,5
        or      edx,1
        imul    eax,edx
        imul    eax,eax,36
        call    cosine
        fst     dword [rdi]
        test    cl,64                   ; every second moment, every second band is turned round
        jz      .even
        fchs
.even:  fstp    dword [rdi+2000h]
        scasd
        inc     ecx
        cmp     ch,8
        jb      .wave

        ; ---- one frame after the other
        pop     rax
        mov     [M(mAt)],eax            ; where we are in the file
        pop     qword [M(mEnd)]
        mov     dword [M(mRow)],ROW
        jmp     .lost
.done:  mov     eax,[M(mEarly)]
        shl     eax,2
        sub     r15d,eax
        mov     eax,PCM
        cmp     r15d,eax
        cmovb   r15d,eax
        ret
.miss:  inc     dword [M(mAt)]
.lost:  PUT     r8,3                    ; only what is there three times in a row is a frame
        jmp     .scan
.next:  PUT     r8,1
.scan:  mov     edi,[M(mAt)]
        cmp     edi,[M(mEnd)]
        jae     .done
        cmp     r15d,PCM+PCMMAX
        jae     .done
        mov     r9d,[M(mLike)]
.ahead: call    head
        jc      .miss
        add     edi,edx
        cmp     edi,[M(mEnd)]
        ja      .miss
        dec     r8d
        jnz     .ahead
        mov     [M(mLike)],r9d
        mov     edi,[M(mAt)]
        call    head
        add     [M(mAt)],edx            ; the next one
        mov     r12d,eax                ; r12 = the head
        call    rate                    ; the widths of its bands: 2 = 8000 Hz, 22050, 24000, 16000, 44100, 48000, 8 = 32000
        lea     eax,[rax+rcx*2]
        add     eax,ecx
        cmp     al,2                    ; 11025 and 12000: as 16000
        jae     .known
        mov     al,5
.known: shl     eax,7
        add     eax,BANDS-256
        mov     [M(mWide)],eax
        bt      r12d,19
        setnc   [M(mLow)]               ; 1: MPEG 2 or 2.5
        imul    ecx,[M(mLow)],-15             ; how long the description is: 32 bytes, 17 at the low rates; one channel: 17 or 9
        add     ecx,32
        cmp     r12b,0C0h
        setb    [M(mTwo)]               ; 1: two channels
        jb      .two
        add     ecx,2
        shr     ecx,1
.two:   lea     esi,[rdi+rcx+4]
        ; Many files begin with a frame that is none: how much silence the encoder has put before and after the music
        cmp     r15d,PCM
        jne     .music
        mov     eax,[rsi]
        cmp     eax,'Xing'
        je      .label
        cmp     dword [rdi+36],'VBRI'
        je      .next
        cmp     eax,'Info'
        jne     .music
.label: cmp     byte [rsi+120],'L'
        jne     .next
        movbe   eax,[rsi+140]
        mov     edx,eax
        and     edx,4095
        sub     edx,529
        jb      .none
        mov     [M(mEarly)],edx
.none:  shr     eax,12
        and     eax,4095
        add     eax,529
        shl     eax,2
        sub     r15d,eax
        jmp     .next

.music: bt      r12d,16                 ; a checksum
        jc      .sum
        inc     esi
        inc     esi
.sum:   push    rsi
        ; first the description. Where the bits of this frame begin: so many bytes before the end of those we have
        sub     esi,ecx
        shl     esi,3
        mov     ecx,[M(mTwo)]           ; it begins with 20 bits, one channel: 18, low rates: half of it. The first 9 (8) say where
        lea     ecx,[rcx+rcx+18]        ; the numbers are, the last which scales the second half takes over from the first
        mov     eax,ecx
        mov     ecx,[M(mLow)]
        shr     eax,cl
        lea     r8d,[rax+rcx-9]
        xchg    ecx,eax
        call    get
        mov     [M(mAgain)],eax
        mov     [M(mSide)],esi
        and     dword [M(mNow)],0
        mov     ecx,r8d
        shr     eax,cl
        mov     edi,[M(mRow)]
        mov     edx,edi
        sub     edx,eax
        shl     edx,3
        mov     [M(mMain)],edx
        ; the bits of all frames go into one long row
        pop     rsi
        mov     ecx,[M(mAt)]
        sub     ecx,esi
        rep movsb
        mov     [M(mRow)],edi
        movzx   eax,r12b                ; how left and right belong together: 1 one channel and a direction, 2 middle and difference
        xor     al,40h
        cmp     al,40h
        jb      .joint
        xor     eax,eax
.joint: shr     eax,4
        mov     [M(mJoint)],eax

        PUT     rax,2
        sub     eax,[M(mLow)]
.half:  push    rax
        xor     ebx,ebx
.read:  call    channel
        inc     ebx
        cmp     ebx,[M(mTwo)]
        jbe     .read
        cmp     dword [M(mJoint)],0
        je      .apart
        call    stereo
.apart: xor     ebx,ebx
.play:  call    sound
        inc     ebx
        cmp     ebx,[M(mTwo)]
        jbe     .play
        add     r15d,576*4
        mov     eax,[M(mAgain)]
        mov     [M(mNow)],eax
        pop     rax
        dec     eax
        jnz     .half
        jmp     .next

empty:  mov     [M(mJoint)],eax         ; (all the other channels of this frame are not there, either)
        pop     rdi
        ret
; ---- the 576 numbers of channel ebx
channel:
        imul    edi,ebx,576*4
        add     edi,X
        push    rdi
        mov     ecx,576
        xor     eax,eax
        rep stosd
        mov     [M(mKinds)+rbx*8],rax
        cmp     dword [M(mMain)],ROWBIT ; bits that are not there: silence
        jb      empty
        mov     esi,[M(mSide)]
        lea     edi,[M(mLen)]
        imul    r8d,[M(mLow)],5000h
        add     r8d,1489Ch
        call    fields                  ; mLen, mPairs, mGain, mCode, mSpecial
        test    eax,eax
        jz      .plain
        mov     r8d,3335512h
        call    fields                  ; mKind, mMixed, mTab x 2, mSub x 3
        xor     r9d,r9d                 ; long bands only
        PUT     rcx,8                   ; the second table begins with this band
        PUT     rdx,22                  ; so many long bands
        cmp     byte [M(mKind)],2
        jne     .set
        mov     r9b,4                   ; short ones
        inc     ecx
        xor     edx,edx
        cmp     [M(mMixed)],edx
        je      .set
        mov     r9d,[M(mLow)]           ; both
        lea     edx,[r9+r9-8]
        neg     edx
        mov     ecx,edx
        shl     r9d,4
        sub     r9d,8
.set:   PUT     rax,99
        jmp     .both
.plain: stosd
        stosd
        mov     r8d,34555h
        call    fields                  ; mTab x 3, how many bands the first and the second table have
        mov     ecx,[M(mSub)+4]
        inc     ecx
        lea     eax,[rcx+rax+1]
        PUT     rdx,22
        xor     r9d,r9d
.both:  mov     [M(mFirst)],ecx
        mov     [M(mSecond)],eax
        mov     [M(mLongs)],edx
        mov     r8d,111h
        sub     r8d,[M(mLow)]
        call    fields                  ; mPre, mScale, mFours
        mov     [M(mSide)],esi
        mov     rax,[M(mKind)]
        mov     [M(mKinds)+rbx*8],rax
        mov     esi,[M(mMain)]
        mov     eax,[M(mLen)]
        add     [M(mMain)],eax

        ; the scale of every band, in four groups with a length each
        xor     r8d,r8d                 ; which groups stay as they are
        mov     eax,[M(mCode)]
        mov     r10d,LINES
        cmp     [M(mLow)],r8d
        jne     .low
        cmp     byte [M(mLongs)],22
        jne     .new
        mov     ecx,[M(mTwo)]
        sub     ecx,ebx
        shl     ecx,2
        mov     r8d,[M(mNow)]
        shr     r8d,cl
.new:   movzx   edx,byte [bLen+rax]
        imul    eax,edx,6
        and     edx,15
        sub     eax,edx
        jmp     .range
.low:   test    [M(mJoint)],bl          ; the right one holds directions
        jz      .range
        shr     eax,1
        setc    [M(mFine)]
        add     r10d,3*16
.range: movzx   edx,byte [r10]
        shl     edx,2
        add     r10d,16
        sub     eax,edx
        jae     .range
        add     eax,edx
        cmp     r10d,LINES+48
        jne     .digits
        inc     dword [M(mPre)]
.digits: PUT    rcx,3
.digit: movzx   r11d,byte [r10+rcx-16]
        cdq
        div     r11d
        mov     [M(mSize)+rcx*4],edx
        loop    .digit
        mov     [M(mSize)],eax
        lea     r9d,[r9+r10-12]
        imul    edi,ebx,42*8
        add     edi,SCALES
        mov     [M(mScales)],edi
        xor     r10d,r10d
.group: movzx   r11d,byte [r9+r10]
.one:   dec     r11d
        js      .full
        test    r8b,8
        jnz     .keep
        mov     ecx,[M(mSize)+r10*4]
        call    get
        mov     [rdi],eax
        mov     [rdi+4],eax
.keep:  add     edi,8
        jmp     .one
.full:  add     r8d,r8d
        inc     r10d
        cmp     r10d,4
        jb      .group
        ; the last band has no scale, and its direction is that of the one before
        cmp     dword [M(mLongs)],22
        sbb     edx,edx
        shl     edx,4
        PUT     rcx,3
.last:  mov     eax,[edi+edx-4]
        mov     [rdi+4],eax
        and     dword [rdi],0
        add     edi,8
        loop    .last

        ; the numbers: pairs, then fours of 0 and 1
        vpcmpeqd xmm0,xmm0,xmm0
        vmovdqu [M(mHeard)],xmm0
        pop     rdi
        or      r13d,-1                 ; r13 = band
        mov     r14d,576                ; r14 = how many numbers there is room for
        call    nextb
.code:  mov     ecx,804h                ; 4 bits a number, 8 in all
        dec     dword [M(mPairs)]
        js      .fours
        test    r14d,r14d
        jg      .look
        ret
.end:   ret
.fours: cmp     r14d,4
        jl      .end
        cmp     esi,[M(mMain)]
        jae     .end
        mov     ecx,401h
        mov     r11d,[M(mFours)]
        add     r11d,LOOKNR+TREES-2
        shl     r11d,20
.look:  call    look
        mov     rdx,rax
        shr     rdx,45
        mov     r8d,edx
        and     edx,-2048                   ; most codes are short: 11 bits are enough, and they are always in the same few places
        movzx   edx,word [r11+rdx*2]    ; the numbers in dh, how long the code is in dl
        cmp     dl,8
        jbe     .found
        movzx   edx,word [r11+r8*2]
.found:
        shlx    r8,rax,rdx
        movzx   eax,dl
        add     esi,eax
        cmp     cl,4
        je      .number
        movzx   eax,dh                  ; four that do not fit any more are none
        popcnt  eax,eax
        add     eax,esi
        cmp     eax,[M(mMain)]
        ja      .end
.number: xor    eax,eax
        shld    ax,dx,cl
        shl     edx,cl
        cmp     al,15
        jne     .small
        push    rcx                     ; 15: more bits follow
        mov     ecx,[M(mMore)]
        xor     eax,eax
        shld    rax,r8,cl
        shl     r8,cl
        add     eax,15
        add     esi,ecx
        pop     rcx
.small: test    eax,eax
        jz      .zero
        mov     [M(mHeard)+r12*4],r13d
        mov     [M(mHeard)+12],r13d
        inc     esi                     ; the sign
        add     r8,r8
.zero:  adc     eax,eax
        vmulss  xmm0,xmm1,[POWER+rax*4]
        vmovss  [rdi],xmm0
        add     edi,r10d
        dec     r14d
        dec     r9d
        jnz     .band
        call    nextb
.band:  sub     ch,cl
        jnz     .number
        jmp     .code

; The next band. r13 = its number, rdi = where its first line stands, r10 = bytes to the next one, r9 = how many,
; r11 = its table, xmm1 = its loudness, r12 = which of three short moments (3: long)
nextb:  push    rcx
        push    rdx
        inc     r13d
        PUT     rcx,2
        cmp     r13d,[M(mFirst)]
        sbb     ecx,0
        cmp     r13d,[M(mSecond)]
        sbb     ecx,0
        mov     eax,[M(mTab)+rcx*4]
        xor     ecx,ecx
        cmp     al,16
        jb      .few
        movzx   ecx,byte [MORE-16+rax]
        shr     eax,3
        add     al,14
.few:   mov     [M(mMore)],ecx
        add     eax,LOOKNR
        shl     eax,20
        xchg    r11d,eax
        mov     ecx,[M(mScales)]
        mov     ecx,[rcx+r13*8]
        xor     edx,edx
        mov     eax,r13d
        sub     eax,[M(mLongs)]
        jae     .short
        PUT     r10,4
        PUT     r12,3
        mov     r9d,[M(mWide)]
        mov     r9d,[r9+r13*4]
        cmp     [M(mPre)],edx
        je      .loud
        lea     edx,[r13+r13-22]        ; the highest long bands may be a little louder
        mov     eax,BENDS
        shrx    rax,rax,rdx
        xor     edx,edx
        and     eax,3
        add     ecx,eax
        jmp     .loud
.short: imul    edx,[M(mMixed)],9
        add     eax,edx
        cdq
        PUT     r10,3
        div     r10d
        mov     r12d,edx
        mov     r10b,12
        mov     r9d,[M(mWide)]
        mov     r9d,[r9+rax*4+SHORTS]
        test    edx,edx
        jz      .first
        imul    eax,r9d,-12
        lea     edi,[rdi+rax+4]
        jmp     .sub
.first: cmp     r13d,[M(mLongs)]
        je      .sub
        sub     edi,8
.sub:   mov     edx,[M(mSub)+r12*4]
.loud:  mov     eax,ecx
        mov     ecx,[M(mScale)]
        inc     ecx
        shl     eax,cl
        lea     eax,[rax+rdx*8]
        sub     eax,[M(mGain)]
        vmovss  xmm1,[LOUD+(ZERO+214)*4+eax*4]
        pop     rdx
        pop     rcx
        ret

; ---- left and right
stereo: or      r13d,-1
        mov     edi,X
        mov     r14d,576
.band:  call    nextb
        vmovss  xmm2,[LOUD+(ZERO+2)*4]  ; the root of 1/2
        vmovaps xmm4,xmm2
        test    byte [M(mJoint)],1
        jz      .both
        cmp     r13d,[M(mHeard)+r12*4]  ; above what the right channel holds?
        jle     .both
        mov     eax,[M(mScales)]
        mov     eax,[rax+r13*8+4]
        vmovss  xmm3,[LOUD+ZERO*4]      ; 1
        cmp     byte [M(mLow)],0
        jne     .low
        cmp     al,7                    ; no direction
        jae     .both
        mov     [M(mSize)],eax          ; an angle, in steps of 15 degrees
        fldpi
        fimul   dword [M(mSize)]
        fidiv   word [cTwelve]
        fsincos
        fadd    st0,st1
        fdivp
        fstp    dword [M(mSize)]
        vmovss  xmm2,[M(mSize)]
        vsubss  xmm3,xmm3,xmm2
        jmp     .line
.low:   inc     eax
        shr     eax,1
        pushfq
        mov     ecx,[M(mFine)]
        shl     eax,cl
        vmovss  xmm2,[LOUD+ZERO*4+eax*4]
        popfq
        jnc     .line
        vmovaps xmm0,xmm2
        vmovaps xmm2,xmm3
        vmovaps xmm3,xmm0
        jmp     .line
.both:  vmovaps xmm3,xmm4
        test    byte [M(mJoint)],2
        jnz     .line
        mov     eax,r9d                 ; nothing to do
        imul    eax,r10d
        add     edi,eax
        sub     r14d,r9d
        ja      .band
        ret
.line:  vmovss  xmm0,[rdi]
        vmulss  xmm5,xmm4,[rdi+576*4]
        vmulss  xmm1,xmm0,xmm3
        vfmadd132ss xmm0,xmm5,xmm2
        vsubss  xmm1,xmm1,xmm5
        vmovss  [rdi],xmm0
        vmovss  [rdi+576*4],xmm1
        add     edi,r10d
        dec     r14d
        jz      .end
        dec     r9d
        jnz     .line
        jmp     .band
.end:   ret

; ---- the sound of channel ebx
sound:  imul    esi,ebx,576*4
        add     esi,X
        push    rsi
        PUT     rcx,31                  ; neighbouring bands have leaked into each other: undo it. Short moments do not
        cmp     byte [M(mKinds)+rbx*8],2
        jne     .leak
        mov     ecx,[M(mKinds)+4+rbx*8]
.leak:  jrcxz   .clean
        vmovaps ymm3,[M(mStay)]
        vmovaps ymm4,[M(mLeak)]
.pair:  add     esi,72
        vmovups ymm0,[rsi]
        vperm2f128 ymm1,ymm1,[rsi-32],23h       ; the eight below, the nearest first
        vpermilps ymm1,ymm1,1Bh
        vmulps  ymm2,ymm0,ymm3
        vfnmadd231ps ymm2,ymm1,ymm4
        vmovups [rsi],ymm2
        vmulps  ymm1,ymm1,ymm3
        vfmadd231ps ymm1,ymm0,ymm4
        vperm2f128 ymm1,ymm1,ymm1,1
        vpermilps ymm1,ymm1,1Bh
        vmovups [rsi-32],ymm1
        loop    .pair
.clean: pop     rsi

        ; 32 bands of 18 numbers become 32 bands of 36 moments; the second half waits for the next time
        imul    edi,ebx,32*256
        add     edi,MOMENTS
        xor     r9d,r9d
.band:  push    rsi
        push    rdi
        lea     esi,[rdi+72]
        PUT     rcx,36
        rep movsd
        pop     rdi
        pop     rsi
        mov     edx,[M(mKinds)+rbx*8]
        mov     eax,[M(mKinds)+4+rbx*8] ; the lowest two bands may be long while all others are short
        add     eax,eax
        cmp     r9d,eax
        jae     .kind
        xor     edx,edx
.kind:  shl     edx,13
        add     edx,BACK
        PUT     rcx,18
        PUT     r8,4
        call    mix
        add     edi,256
        inc     r9d
        cmp     r9d,32
        jb      .band

        ; 18 times 32 bands become 32 samples: a row of 64, and every second half of the last 16 rows
        imul    edi,ebx,33*256
        add     edi,ROWS+15*256
        mov     r11d,r15d
        mov     r10d,WAVE
        xor     r9d,r9d
.slot:  push    rdi
        xor     eax,eax
        PUT     rcx,64
        rep stosd
        pop     rdi
        imul    esi,ebx,32*256
        lea     esi,[rsi+r9*4+MOMENTS]
        mov     edx,r10d
        xor     r10d,2000h
        PUT     rcx,32
        mov     r8d,256
        call    mix
        mov     edx,WINDOW
.out:   vxorps  ymm0,ymm0,ymm0
        mov     eax,edi
        mov     r8d,128
        PUT     rcx,16
.tap:   vmovups ymm1,[rax]
        vfmadd231ps ymm0,ymm1,[rdx]
        sub     eax,r8d
        btc     r8d,8
        sub     edx,-128
        loop    .tap
        sub     edx,2048-32
        add     edi,32
        vcvtps2dq ymm0,ymm0
        vpackssdw ymm0,ymm0,ymm0
        vpunpcklwd ymm0,ymm0,ymm0       ; to both sides,
        test    ebx,ebx
        jz      .one
        vpblendw ymm0,ymm0,[r11],55h    ; the second channel only to the right
.one:   vmovdqu [r11],ymm0
        add     r11d,32
        test    dl,127
        jnz     .out
        sub     edi,-128
        inc     r9d
        cmp     r9d,18
        jb      .slot
        lea     esi,[rdi-15*256]
        lea     edi,[rdi-33*256]
        mov     ecx,15*64
        rep movsd
        ret
