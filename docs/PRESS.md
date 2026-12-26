# The packer

`tools/press.c` packs a finished Windows program into a smaller one that unpacks itself in memory. `src/unpress.asm` is the unpacker, about 600 bytes. No other tools.

| Command | |
|---|---|
| `./build.sh win` | `build/artscii.exe` packed, `build/artscii-plain.exe` not |
| `PACK=0 ./build.sh win` | not packed, with `--shot --bench --wav --listen` (1,600 bytes, not in the packed one) |
| `PRESS="-t 120" ./build.sh win` | searches two minutes for better settings and prints them |
| `build/press IN.exe OUT.exe -d build/win` | another program |

| Switch of `press` | |
|---|---|
| `-t SECONDS` | search; prints `-m -S -b -e -l` for the next time |
| `-r` | without icon, version, manifest |
| `-v` | more output |
| `-s FILE` | unpacker source |
| `-d DIR` | folder for the pieces |
| `-n FILE` | nasm |

Virus scanners distrust programs that unpack themselves. `PACK=0` avoids that.

## Size

| Bytes, 26 December 2026 | |
|---|---:|
| `artscii-plain.exe` | 158,208 |
| `artscii.exe` | 65,536, used: 65,178 |
| Limit | 65,536 |

Unpacking: 0.5 to 0.8 s and 134 MB of memory on a 2.3 GHz Xeon; the memory is given back before the show.

## Method

| Step | |
|---|---|
| Prediction | 16 models, each looks at a chosen set of the last 8 bytes; one set for code, one for data |
| Mixing | the predictions are weighted, the weights adapt after every bit (context mixing) |
| Coding | binary arithmetic coding |
| Code | targets of calls and addresses of variables are stored as absolute places |
| Relocations | marked in the pointer itself, no list |
| Data that is packed already | copied |
| Windows functions | the file names five; the other 63 names are packed, the unpacker looks them up |

## Check

`press` unpacks its result and compares every byte. `test/unpress.c` runs the real unpacker on Linux and compares the memory; `build.sh` does this every time.

## Not possible

Libraries, 32-bit programs, thread-local variables, exceptions, a load configuration (added by Microsoft's linker), programs without relocations.
