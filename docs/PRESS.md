# The packer

`tools/press.c` makes a small `artscii-packed.exe` out of the finished `artscii.exe`. `src/unpress.asm` is the unpacker that
the small program carries in front: less than 600 bytes. Both are our own, nothing else is needed but a C compiler and nasm.

**Start with the plain `artscii.exe`.** The packed one does exactly the same and is made for competitions where bytes count.
Some virus scanners distrust any program that unpacks itself, whoever wrote it.

| | command |
|---|---|
| Linux | `PACK=1 ./build.sh win` |
| Linux, two minutes of searching first | `PACK=1 PRESS="-t 120" ./build.sh win` |
| Windows | `build.bat packed` |
| any other program | `build/press in.exe out.exe -d build` |

## Numbers

Bytes of the finished file, 26 December 2026:

| | plain | zip (zopfli) | xz -9 | packed by us, able to run |
|---|---:|---:|---:|---:|
| C# version | 66,560 | 34,088 | 31,704 | **26,112** |
| assembler + C version | 347,648 | 227,126 | 217,736 | **183,808** |

| what is inside, bytes | C# | assembler + C |
|---|---:|---:|
| header | 512 | 512 |
| icon, version | 1,224 | 1,152 |
| names of the Windows functions | 1,752 | 1,952 |
| unpacker | 562 | 595 |
| code | 43,328 -> 15,253 | 231,592 -> 89,953 |
| data | 19,256 -> 6,569 | 37,808 -> 13,917 |
| the map, which is packed already | | 75,216 |

The file is then filled up to a multiple of 512, as Windows wants it.

* `-t 70` (a longer search) made the assembler + C version 512 bytes smaller; for C# it saved 187 bytes, too few for a step of 512.
* `-r` leaves out icon and version: 25,088 and 182,272 bytes.
* Unpacking takes 0.19 s (C#) and 0.75 s (assembler + C) of processor time on one core of a busy 2.3 GHz server, and 67 or
  134 MB of memory, which are given back before the program starts. It is about 3 millionths of a second for every byte of code and data.

## How it works

**Guess the next bit.** If you know what comes next, nobody has to tell you. The unpacker writes the program bit by bit and
guesses each bit before it reads it. The packer made the same guesses and only wrote down where they were wrong, and by how much:
a bit that was expected with 99 % costs a seventieth of a bit, a surprise costs several.

**One long number.** All of that is a single binary fraction between 0 and 1. The range from 0 to 1 is cut in two, as large as
"one" and "zero" are likely; the bit says which part goes on, and that part is cut again. At the end any number inside
the last, tiny range tells the whole story. This is arithmetic coding, and it can spend a hundredth of a bit.

**Sixteen guessers.** Each one looks at some of the last eight bytes, for example the last two, or the third and the sixth, and
at the bits of the present byte that are known. It counts how often a one and how often a zero followed the last times it saw just
that. The newest answer counts most: whenever something else happens than before, the old count shrinks to a quarter. Which bytes a
guesser looks at is one byte in the file, its *mask*. There is one set of masks for code and one for data, and `-t` looks for better
ones: exchange one guesser, keep it if the file gets smaller.

**Weights.** The answers are turned into logarithms of odds ("four to one"), multiplied by weights and added. After every
bit the weights of those who were right grow a little, the others shrink. There are five sets of weights, chosen by the present
byte and the four before it, so after a byte that starts a jump others are trusted than in the middle of a number.
(This family of methods is called context mixing.)

**Calls and variables.** Machine code says "the function 5,120 bytes further on", and from every place that is another number.
The packer writes down the place of the function itself; then the same function is the same four bytes everywhere. The same goes for
variables. This makes the packed code 5 % (assembler + C) and 10 % (C#) smaller. The unpacker turns the places back into distances.

**Pointers.** Windows puts a program at a random address, so real pointers have to be corrected at the start. Normally there
is a list of them. We write a mark into the upper half of each pointer that nothing else in the data has there, and need no list.

**What is packed already** (the map) is found by itself: where guessing costs more than copying, it is copied.

## What happens at the start

1. Windows loads a program with two sections: `.text`, which may be read and run, and `.bss`, empty memory which may be read and
   written. It looks up all functions the program uses.
2. The unpacker takes some memory, writes the old program into `.bss` and gives the memory back.
3. It turns places into distances, corrects the pointers and copies the addresses of the functions to where the program expects them.
4. It asks Windows to make the code runnable *and no longer writable* (`VirtualProtect`), and jumps to its first instruction.

So that nobody has to guess what this file is up to:

* no memory is ever writable and runnable at once,
* the table of Windows functions is complete and readable, as in every other program. (Looking them up ourselves would save an
  estimated 1,000 bytes, but it is also what programs do that have something to hide.)
* normal header, normal names, icon and version where the Explorer finds them, random address allowed,
* no file is written, no other program is started, nothing stays.

One thing differs from the plain program: the constants, too, are in memory that may be written.

## How we know that it is right

* The packer unpacks what it packed and compares every byte. It refuses to write a file that does not come out the same.
* `test/unpress.c` runs the real unpacker on Linux, at another address than the one in the file, and compares the memory with the
  original program: 63,540 and 42,576,168 bytes, none wrong. `PACK=1 ./build.sh` does this every time.
* Under Wine 9 the pictures of `--shot` at three moments are the same to the last bit, plain and packed; the window opens, and
  Escape ends the program with exit code 0.
* The same guesses on every processor: only additions, multiplications, divisions and roundings that the standard for floating point
  numbers fixes to the last bit. The packed bytes are the same from GCC with and without AVX, from Clang, and from the Windows build.
* **Not tested yet:** a real Windows (so `build.bat packed` neither), a processor from AMD, and what virus scanners say.

## What it can not pack

It says so and stops: libraries, 32-bit programs, programs with thread variables, exceptions, a load configuration (Microsoft's
linker adds one with its own C library) or without a list of pointers. The list for stepping back out of functions after a crash
is left out, so a debugger sees less.
