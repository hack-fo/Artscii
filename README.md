# artscii, real time: assembler only

State: in development. 4,608 bytes, not packed.

## Needs

Windows 10/11 64-bit, processor with AVX2 and FMA. Nothing else.

## Build

Any system with [NASM](https://www.nasm.us):

```bash
git clone -b realtime-asm https://github.com/hack-fo/artscii.git
```
```bash
cd artscii/src && nasm -f bin -o artscii4k.exe intro.asm
```

| Switch | |
|---|---|
| `-DTEST` | with test switches, see `src/test.inc` |

## Files

| File | |
|---|---|
| `src/intro.asm` | start, window, main loop |
| `src/shape.inc` | the shapes |
| `src/trace.inc` | rays and light |
| `src/synth.inc` | sound |
| `src/data.inc`, `src/tables.inc` | numbers |
| `src/pe.inc`, `src/imports.inc` | header of the exe, functions of Windows |

Licence: MIT. Other versions: [assembler + C](../../tree/realtime-asm-c), [C#](../../tree/realtime-csharp). Films: [main](../../tree/main).
