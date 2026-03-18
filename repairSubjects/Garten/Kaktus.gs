hide;
set_x 105;
set_y 60;
set_size 20;
costumes "assets/71153bd6342e5a61fb4d5fbd4155716a.png" as "Kaktus 1";
onflag {
    hide;
    wait 2;
    forever {
        clone;
        wait 2;
    }
}
onclone {
    goto_random_position;
    until distance_to_mouse_pointer() > 100 {
        goto_random_position;
    }
    show;
}
on "Spiel zu Ende" {
    stop_other_scripts;
    glide "G\u00e4rtnerin", 2;
}
