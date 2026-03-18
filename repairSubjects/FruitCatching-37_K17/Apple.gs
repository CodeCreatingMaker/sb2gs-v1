set_x -132;
set_y 170;
set_size 50;
costumes "assets/6d0755b91a3ad976e2c6ca92c6e51b80.svg" as "apple";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop";
onflag {
    set_size 50;
    forever {
        goto random(-230, 230), 170;
        wait 4;
        glide random(-230, 230), -170, 1;
    }
}
onflag {
    punkte = 0;
    forever {
        if touching_mouse_pointer() {
            punkte += 5;
        }
    }
}
