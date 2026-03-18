set_x -100;
set_y -15;
set_size 80;
costumes "assets/6d0755b91a3ad976e2c6ca92c6e51b80.svg" as "apple";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop";
onflag {
    timer_ = 30;
    until timer_ == 0 {
        wait 1;
        timer_ += -1;
    }
}
onflag {
    forever {
        goto -100, 175;
        set_size 50;
        until touching_color("#ff0000") or touching_mouse_pointer() {
            change_y -5;
        }
        if touching_color("#ff0000") {
            say "Game over!", 1;
            stop_all;
        }
        if touching_mouse_pointer() {
            punkte2 += 5;
            say 5, 2;
        }
        goto random(-153, 155), 170;
    }
}
