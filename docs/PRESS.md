# The packer

`tools/press.c` packs a finished Windows program into a smaller one that unpacks itself in memory. `src/unpress.asm` is the unpacker. Needs NASM.

| Command | |
|---|---|
| `./build.sh win` | `build/artscii.exe` packed, `build/artscii-plain.exe` not |
| `PACK=0 ./build.sh win` | `build/artscii.exe` not packed |
| `PRESS="-t 120" ./build.sh win` | searches two minutes for better settings and prints them |
| `build/press IN.exe OUT.exe -d build/win` | another program |

| Switch of `press` | |
|---|---|
| `-t SECONDS` | search; prints `-e -l -g -f -m` for the next time |
| `-w` | writes nothing; packed bytes of code and data with a fraction, to compare two builds |
| `-b BITS` | memory of the unpacker: 2^BITS x 4 bytes, default 25 |
| `-p PRIME` | how a situation becomes a place in it |
| `-r` | without the icon |
| `-v` | more output |
| `-s FILE` | unpacker source |
| `-d DIR` | folder for the pieces |
| `-n FILE` | nasm |

## Size

| Bytes, 27 December 2026 | GCC 13.3 | GCC 14.2 | GCC 16.2 |
|---|---:|---:|---:|
| `artscii-plain.exe` | 166,400 | 166,912 | 164,864 |
| `artscii.exe` | 60,928 | 60,928 | 60,928 |
| used of it | 60,579 | 60,645 | 60,435 |
| `NOASM=1` | 63,488 | | |
| `EXTRAS=1` | 155,648 | | |

Files are multiples of 512. Limit: 65,536. `PRESS="-t 120"`: 6 to 19 bytes less, by the load of the machine.

| Part of `artscii.exe`, GCC 13.3 | Bytes | Packed |
|---|---:|---:|
| code | 137,640 | 48,813 |
| data and the names of 69 Windows functions | 27,872 | 9,622 |
| unpacker, with 23 bytes of tables | | 995 |
| icon | | 488 |
| header, with 162 bytes of tables of the unpacker | | 512 |
| table for Windows | | 149 |

| On one core of a 2.3 GHz Xeon, other programs running | |
|---|---:|
| Unpacking, processor time, 5 runs | 0.52 to 0.74 s |
| Memory while it unpacks, given back before the show | 143 MB |
| Packing and check | 2 s |

## Method

| Step | |
|---|---|
| Prediction | 24 models, each looks at a chosen set of 15 things: 5 of the last 6 bytes; what came last after the same two bytes; what came last in the same field after the same opcode; field, opcode, ModRM, prefix; the same of the instruction before; the opcode before that. One choice for code, one for data |
| Counting | zeros and ones for every situation; the other kind drops to an eighth; 16 bits tell situations apart |
| Instructions | the unpacker follows prefixes, VEX, opcode, ModRM with two lists, 72 bytes |
| Mixing | 9 sets of weights, chosen by 8 of these things and by the number of models that see something new; the weights adapt after every bit |
| Correction | the sum is corrected by what was wrong at the same bits, the same field and the same size of the sum |
| Coding | binary arithmetic coding |
| Calls, variables | absolute places, highest byte first. A constant less than 64 bytes behind the last one: only the step |
| Relocations | marked in the pointer itself, no list |
| Data that is packed already | copied |
| Windows functions | the file names five; the other 64 names are packed, the unpacker looks them up |

| Tried, not used | |
|---|---|
| Two layers of weights; two answers from every model | 70 bytes less before the longer unpacker |
| Learning that slows down | no gain |
| Conditional jumps as absolute places | no gain |
| 67 MB instead of 134 MB | 45 to 70 bytes more |
| Other orders of the source files, searched for 7 minutes | 22 bytes less with GCC 13.3, 76 with GCC 16.2 |

## Switches of GCC

In `build.sh` and `build.bat`; with GCC 13.3 no picture changes. Bytes more in the packed program of 05:20 UTC, 27 December 2026, without this one switch:

| Switch | GCC 13.3 | GCC 16.2 |
|---|---:|---:|
| `-fno-schedule-insns2` | 2,678 | 2,476 |
| `-fno-move-loop-invariants` | 1,148 | 1,206 |
| `-fno-tree-loop-im` | 613 | 548 |
| `--param=gcse-cost-distance-ratio=0` | 322 | 290 |
| `-fno-tree-loop-optimize` | 118 | 430 |
| `-fno-reorder-functions` | 293 | 258 |
| `-fira-algorithm=priority` | 178 | 422 |
| `-fno-tree-reassoc` | 149 | 267 |
| `-fno-tree-dominator-opts` | 229 | 99 |
| `-fno-peephole2` | 149 | 140 |
| `-fno-caller-saves` | 104 | 172 |
| `-fno-store-merging` | 136 | 60 |
| the other 16 together | 365 | 391 |
| all together | 6,366 | 6,453 |

Other switches for `scene_mirrors.c`, `scene_whirl.c`, `scene_trip.c` and `decode_mp3.c`: with the usual ones some points and samples would change.

## Check

`press` unpacks its result and compares every byte. `test/unpress.c` runs the real unpacker on Linux and compares the memory; `build.sh` does this every time.

| Tested, 27 December 2026 | |
|---|---|
| Unpacker on Linux: GCC 13.3, 14.2, 16.2, `EXTRAS=1`, `NOASM=1`, `press -r` | 0 wrong bytes |
| Wine 9: window, full screen, pause, other scene, song, plan, end | yes |
| Wine 9, packed program against the Linux program: 110 pictures, `EXTRAS=1` 5 pictures, `--wav` | the same; in 8 pictures (7 tunnel, 1 knot) 1 to 17 points by 1 of 255 |
| `press` built with GCC for Windows, in Wine | the same size as on Linux |
| Linux, with these switches of GCC and without: 1,974 moments of 140 songs and the own track, `EXTRAS=1` 124 moments, `--wav` | the same |
| Windows Server 2025, GCC 15.2, version of 05:20 UTC, 27 December 2026: pictures, own track, song, plan, windows, end; the same pictures packed and not packed | yes |

## Not possible

Libraries, 32-bit programs, thread-local variables, exceptions, a load configuration (added by Microsoft's linker), programs without relocations.
