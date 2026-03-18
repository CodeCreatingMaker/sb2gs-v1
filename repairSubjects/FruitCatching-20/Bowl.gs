set_x -4.949999999999989;
set_y -144;
set_size 125.00000000000003;
set_rotation_style_left_right;
costumes "assets/e3afacb438653c191b0aee99fe725f55.svg" as "bowl-a";
sounds "assets/53a3c2e27d1fb5fdb14aaf0cb41e7889.wav" as "boing", "assets/aa488de9e2c871e9d4faecd246ed737a.wav" as "water drop";
onflag {
    goto 0, -145;
}
onkey "right arrow" {
    point_in_direction 90;
    move 10;
}
onkey "left arrow" {
    point_in_direction -90;
    move 10;
}
