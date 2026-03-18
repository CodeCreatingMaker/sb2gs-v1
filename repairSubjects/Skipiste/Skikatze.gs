set_x 106;
set_y 100;
costumes "assets/24ddcb218c1641f309ce5ec01d33dcdb.png" as "skiing", "assets/cfc188ea00d206b2b5b605b77eb82b92.png" as "fallenover";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop";
onflag {
    punktestand = 0;
    switch_costume "skiing";
    goto 0, 100;
    point_in_direction 90;
}
onflag {
    wait 0.5;
    forever {
        change_x 2;
    }
}
onflag {
    wait 0.5;
    until touching_mouse_pointer() {}
    switch_costume "fallenover";
    stop_all;
}
onkey "left arrow" {
    change_x -10;
}
