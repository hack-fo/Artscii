# The packer

`tools/press` packs a finished Windows program into a smaller one that unpacks itself in memory. C#, needs only the .NET SDK. The build runs it.

| Command | |
|---|---|
| `./build.sh win` | `out/artscii.exe` packed, `out/artscii-plain.exe` the same program, not packed |
| `PACK=0 ./build.sh win` | not packed, with the test switches `--acts --shot --bench --wav --listen --size`; the packed one is built without them |
| `PRESS="-t 120" ./build.sh win` | searches two minutes for better settings and prints them |
| `MAP=1 ./build.sh win` | also `out/costs.txt`: packed bytes of every function and table (needs `lld-link`) |
| `dotnet out/press/press.dll IN.exe OUT.exe` | another program |
| `test/unpress.sh` | proves that `tools/press/Unpacker.cs` and `src/unpress.asm` are the same; needs `nasm` |

Windows: `set PACK=0` or `set PRESS=-t 120`, then `build.bat`; off again: `set PACK=`, `set PRESS=`.

| Switch of `press` | |
|---|---|
| `-t SECONDS` | search; prints `-e -l -g -x -m -k` for the next time |
| `-b 24`, `-b 25` | bits of memory: 89 or 157 MB while it unpacks; default: 25 if that saves 0.4 % |
| `-r` | without icon, version, manifest |
| `-v` | more output |
| `-w` | only the packed size, with a fraction: to compare two builds |
| `-c FILE.map` | what every function costs, from the linker's `/MAP` file |
| `-n FOLDER` | pieces for `nasm`, for the test |
| `-f` | copies a third of the data as it is, for the test |

Virus scanners distrust programs that unpack themselves. `PACK=0` avoids that.

## Size

| 29 December 2026 | Bytes |
|---|---:|
| not packed | 219,648 |
| packed | 64,000 |

Header, unpacker, icon: 2,500 bytes, 480 of them for the icon. Unpacking on a 2.3 GHz Xeon: .8 s.

## Method

| Step | |
|---|---|
| Prediction | 28 models. Each looks at a chosen set of the 16 things in the next table; one choice for code, one for data |
| Memory | 64 MB: for every situation two counters, with a check of 16 bits that it is the right one. Two places each; if both are taken, the one that has seen less is given up. A model that has not seen the situation says so |
| Mixing | 8 sets of weights, each chosen by one of the 16 things or by how many models see something new; their sums are added; the weights adapt after every bit, in code a little less with every instruction |
| Correction | behind the mixing: two sums, chosen by the bits of this byte, the field and what the mixing says, learn how wrong it was there |
| Coding | binary arithmetic coding |
| Instructions | the unpacker follows prefixes, VEX, opcode, ModRM and SIB with two lists, 70 and 22 bytes, and knows where every instruction begins |
| Calls, variables | in place of the distance, highest byte first: the number of the function; or up to 128 bytes more or less than the constant before; or the absolute place |
| Jumps | in place of the distance in bytes: in instructions. The unpacker marks the targets ahead and puts the distances in at the end |
| Pointers | marked in the pointer itself, no list |
| Left out | tables for stepping back through the stack, for the garbage collector, for the debugger; the list of parts of the .NET runtime |
| Data that is packed already | copied |
| Windows functions | the file names five; all 65 names are packed, the unpacker looks them up |

| What a model may look at | Code | Data |
|---|:-:|:-:|
| this byte, as far as it is known | yes | yes |
| the last three bytes | yes | yes |
| the fourth, sixth and eighth byte before this one, and 29 to 32 before | | yes |
| what came last after the same two bytes | | yes |
| what came last in the same field after the same opcode and ModRM without its register | yes | |
| the place in a group of four bytes | | yes |
| field, opcode, ModRM, prefix of this instruction | yes | |
| ModRM of this instruction without its register | yes | |
| the register that was named last, apart for instructions with VEX | yes | |
| how many instructions to the next target of a jump: 0 to 7, or more | yes | |
| opcode, ModRM, prefix of the instruction before, opcode of the one before that | yes | |

## Check

`press` unpacks its result twice and compares every byte with the plain program: once with its own C#, once by running the unpacker itself, at another address than Windows would choose. The build stops if one byte differs.

## Not possible

Libraries, 32-bit programs, thread-local variables, exceptions, a load configuration, programs without a list of pointers, more than 65,535 instructions.

## Smaller code from NativeAOT

What the build and the sources do, bytes packed, each measured when it was put in:

| | |
|---|---:|
| `artscii.csproj`: no asking for the garbage collector around calls into Windows | -474 |
| Loops as they are written, no padding (`--codegenopt`) | -416 |
| The optimizer goes three times over every function (`JitOptRepeat`, `JitDisableSimdVN`) | -168 |
| `[module: SkipLocalsInit]` | -267 |
| One copy of a function instead of many (`ONCE` in `src/Tone.cs`, `src/Vec.cs`) | -434 |
| No `fixed` around constant tables (`Text`, `Table` in `src/Demo.cs`) | -626 |
| No `stackalloc` of constant size, but a struct: no check at the end of the function | -85 |
| Which functions are inlined (`INLINE`, `ONCE`): every one tried both ways, the smaller kept; three times, as the packer changed | -590, -309, -350 |
| COM methods through one function | -98 |
