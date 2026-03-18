set_x -58;
set_y -140;
set_size 125.00000000000003;
costumes "assets/e3afacb438653c191b0aee99fe725f55.svg" as "bowl-a";
sounds "assets/53a3c2e27d1fb5fdb14aaf0cb41e7889.wav" as "boing", "assets/aa488de9e2c871e9d4faecd246ed737a.wav" as "water drop";
var time = 0;
var zeit2 = 0;
var punkte2 = 0;
var bunkte = 0;
var timer_ = 0;
var deine_punkte = 0;
var timer_2 = 0;
onflag {
    goto 16, -140;
    forever {
        if key_pressed("left arrow") {
            move -10;
        }
        if key_pressed("right arrow") {
            move 10;
        }
    }
}
onflag {
    zeit = 30;
    repeat 30 {
        wait 1;
        zeit += -1;
    }
}
