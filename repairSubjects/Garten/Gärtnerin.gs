set_x 5;
set_y 50;
set_size 20;
costumes "assets/df7864ab64d050f388720db72a425c98.png" as "G\u00e4rtnerin";
onflag {
    wait 2;
    forever {
        if key_pressed("left arrow") {
            change_x -5;
        }
        if key_pressed("right arrow") {
            change_x 5;
        }
        if key_pressed("up arrow") {
            change_y 5;
        }
        if key_pressed("down arrow") {
            change_y -5;
        }
    }
}
onflag {
    goto -170, 60;
    point_in_direction 90;
    set_size 35;
    punkte = 0;
    say "Gleich geht's los!", 2;
    set_size 20;
}
onflag {
    until touching_mouse_pointer() {}
    stop_other_scripts;
    broadcast "Kaktus ber\u00fchrt";
    switch_backdrop "Ende";
    say "Autsch!";
}
on "Kaktus ber\u00fchrt" {
    repeat 10 {
        change_color_effect 25;
        wait 0.5;
    }
}
