set_x -38;
set_y -144;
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
onkey "right arrow" {
    move 20;
}
onkey "left arrow" {
    move -20;
}
onflag {
    zeit = 30;
    forever {
        wait 1;
        zeit += -1;
        if zeit == 0 {
            say "Ende!", 1;
        }
    }
}
