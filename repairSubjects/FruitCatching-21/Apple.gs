set_x -136;
set_y -152;
set_size 50;
costumes "assets/6d0755b91a3ad976e2c6ca92c6e51b80.svg" as "apple";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop";
onflag {
    show;
    set_size 50;
    goto random(-240, 240), 170;
    until zeit == 0 {
        change_y -7;
        if touching_color("#ff0000") {
            say "Game over!", 1;
            wait 1;
            stop_all;
        }
        if touching_mouse_pointer() {
            punkte += 5;
            goto random(-240, 240), 170;
        }
    }
}
