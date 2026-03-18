set_x -146;
set_y -180;
set_size 50;
costumes "assets/6d0755b91a3ad976e2c6ca92c6e51b80.svg" as "apple";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop";
onflag {
    goto random(-240, 10), 240;
    forever {
        change_y -5;
        if touching_mouse_pointer() {
            punkte += 1;
            goto random(-240, 240), 170;
        }
        if touching_mouse_pointer() {
            say "Game oveer!", 1;
            zeit = 0;
            stop_all;
        }
    }
}
onflag {
    zeit = 30;
}
