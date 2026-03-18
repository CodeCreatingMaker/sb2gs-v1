set_y -145;
set_size 125.00000000000003;
set_rotation_style_do_not_rotate;
costumes "assets/e3afacb438653c191b0aee99fe725f55.svg" as "bowl-a";
sounds "assets/53a3c2e27d1fb5fdb14aaf0cb41e7889.wav" as "boing", "assets/aa488de9e2c871e9d4faecd246ed737a.wav" as "water drop";
var time = 0;
var zeit2 = 0;
var punkte2 = 0;
var bunkte = 0;
onflag {
    goto 0, -145;
    zeit = 30;
    punkte = 0;
    until zeit == 0 {
        if key_pressed("left arrow") {
            point_in_direction -90;
            move 10;
        }
        if key_pressed("right arrow") {
            point_in_direction 90;
            move 10;
            set_rotation_style_do_not_rotate;
        }
    }
}
