#!/bin/sh
# plan.sh - plan files, right, wrong and strange: is the wrong line named, and do the acts fill the music without a gap?
#   test/plan.sh out/artscii [song.flac]                        with a song: is the show right to its end there, too?
#   RUN=wine test/plan.sh out/artscii.exe                       built with PACK=0
prog=$1; song=$2; dir=$(mktemp -d); file=$dir/plan.txt; n=0; bad=0
all=$($RUN "$prog" --acts ${song:+"$song"} | awk '{ sum += $2 } END { print sum }')     # bars of this music
one() { # expected: 0 = a show, else the wrong line; name
    n=$((n + 1))
    text=$(timeout 100 $RUN "$prog" --plan "$file" --acts ${song:+"$song"} 2>/dev/null | tr -d '\r')
    case $text in
        "Plan, line"*) got=$(echo "$text" | sed -n '1s/^Plan, line \([0-9]*\) is wrong\.$/\1/p');;
        "Cannot read the plan.") got=none;;
        *) got=$(echo "$text" | awk -v all="$all" '$1 !~ /^(title|cube|knot|tunnel|tower|whirl|mirrors)/ { print "nonsense: " $0; bad = 1; exit } { sum += $2; s = s || last; last = $2 ~ /s$/ }
            END { if (!bad) print ((s || sum > all - .1 && sum < all + 1) ? 0 : sum " bars, not " all) }');;
    esac
    [ "$got" = "$1" ] || { bad=$((bad + 1)); printf '%s: expected %s, got %s\n' "$2" "$1" "$got"; }
}
check() { printf '%b' "$2" > "$file"; one "$1" "[$2]"; }

check 0 ''
check 0 '\n\n\n'
check 0 '# nothing but this'
check 0 'cube'
check 0 'cube 16'
check 0 'cube 16\n'
check 0 'cube 16\r\nknot 4 brg\r\n\r\ntunnel 4 brg\r\n'
check 0 '\0357\0273\0277cube 16\nknot'
check 0 '  \tcube\t 16   rgb  # the beginning\n\n#\n   knot#x'
check 0 'cube *\ntower *\nwhirl\n'
check 0 'cube brg\ntower * bgr\nwhirl 8 gbr\nknot 4 grb\n'
check 0 'title 3\ncube 13\ntunnel\nmirrors'
check 0 'title'
check 0 'auto'
check 0 'auto 9999'
check 0 'auto 20s\ncube 8\n'
check 0 'auto 9999s\ncube 8\n'
check 0 'tower 1\nwhirl 1 brg\nknot 1 grb\ncube 1 bgr\ntunnel 1 gbr\nmirrors 1'
check 0 'tower 2s\nwhirl 2s brg\nknot 2.4s'
check 0 'auto 3s\ntower 1.9s'
check 0 'tower 9999\nwhirl 9999s'
check 0 'knot 3.5\nknot 7.25 brg\nmirrors 12.5s'
check 0 'cube+31 40\ntunnel+3 60\nwhirl+7'
check 0 'cube+16 200\nmirrors 100'
check 1 'cub 8'
check 1 'Cube 8'
check 1 'cubes 8'
check 1 '16'
check 1 '*'
check 1 '16 cube'
check 1 'cube 0'
check 1 'cube 0.5s'
check 1 'cube 10000'
check 1 'cube 99999999999999999999999999999999999999999999999'
check 1 'cube -4'
check 1 'cube+32 4'
check 1 'cube+-1 4'
check 1 'cube+1.9 4'
check 1 'cube+1. 4'
check 1 'cube+ 8'
check 1 'cube +8'
check 1 'cube+'
check 1 'cube+brg'
check 1 'cube+8s 4'
check 1 'auto+4 8'
check 1 'auto 8 brg'
check 1 'cube 8 8'
check 1 'cube 8 blue'
check 1 'cube 8 brg brg'
check 1 'cube brg 8'
check 1 'cube, 8'
check 2 'cube 8\n<html>'
check 5 '# a\r\ncube 8\r\n\r\n# b\r\nknot 4x\r\n'
check 1 'c\0000u\0000b\0000e\0000'
yes 'cube 1' | head -999 > "$file"; one 0 '999 lines'
yes 'cube 1' | head -1000 > "$file"; one 1000 '1000 lines'
for bytes in 4096 65536; do yes '# to the edge of the memory' | head -c $bytes > "$file"; one 0 "$bytes bytes"; done
yes '# much talk' | head -c 30000000 > "$file"; echo tower >> "$file"; one 0 '30 MB of comments'
yes cube | tr -d '\n' | head -c 30000000 > "$file"; one 1 '30 MB in one line'
head -c 30000000 /dev/zero > "$file"; one 0 '30 MB of zeros'
head -c 1000000 "$prog" > "$file"; one 1 'a program'
rm "$file"; one none 'no such file'
mkdir "$file"; one none 'a folder'
rm -r "$file"
$RUN "$prog" --acts ${song:+"$song"} > "$file"                                  # the show as the program makes it, written and read back
lines=$($RUN "$prog" --plan "$file" --acts ${song:+"$song"} | wc -l)
[ "$lines" = "$(wc -l < "$file")" ] || { echo "what --acts wrote: read back, there are other acts"; bad=$((bad + 1)); }
rm -r "$dir"
echo "$n plan files, $bad wrong"
[ $bad = 0 ]
