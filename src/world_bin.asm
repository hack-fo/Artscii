; world_bin.asm - the packed map (tools/pack_world.py makes it) as a piece of the program.
global world_bin
%ifidn __OUTPUT_FORMAT__, win64
section .rdata rdata align=16
%else
section .rodata align=16
section .note.GNU-stack noalloc noexec nowrite progbits
section .rodata
%endif
world_bin: incbin "data/world.bin"
