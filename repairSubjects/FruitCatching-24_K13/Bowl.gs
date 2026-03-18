set_x -112;
set_y -139;
set_size 125.00000000000003;
costumes "assets/e3afacb438653c191b0aee99fe725f55.svg" as "bowl-a";
sounds "assets/53a3c2e27d1fb5fdb14aaf0cb41e7889.wav" as "boing", "assets/aa488de9e2c871e9d4faecd246ed737a.wav" as "water drop";
onflag {
    forever {
        if key_pressed("right arrow") {
            change_x 15;
        }
        if key_pressed("left arrow") {
            change_x -15;
        }
        if 0 == timer() {
            say "ende", 1;
        }
    }
}
