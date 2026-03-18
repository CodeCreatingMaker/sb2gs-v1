set_y -145;
set_size 125.00000000000003;
costumes "assets/e3afacb438653c191b0aee99fe725f55.svg" as "bowl-a";
sounds "assets/53a3c2e27d1fb5fdb14aaf0cb41e7889.wav" as "boing", "assets/aa488de9e2c871e9d4faecd246ed737a.wav" as "water drop";
onflag {
    goto 0, -145;
    until zeit == 0 {
        if key_pressed("right arrow") {
            move 10;
        }
        if key_pressed("left arrow") {
            move -10;
        }
    }
    say "Ende", 1;
    goto 0, -145;
}
onflag {
    zeit = 30;
    repeat 30 {
        wait 1;
        zeit += -1;
    }
    wait 1;
    zeit = 30;
}
