set_x -54;
set_y 130;
set_size 50;
costumes "assets/c0c871c9bac949e22677d1b4b0a74b79.png" as "M\u00fcnzen";
sounds "assets/32514c51e03db680e9c63857b840ae78.wav" as "Collect";
onflag {
    goto random(-100, 0), 130;
}
onflag {
    show;
    until touching_mouse_pointer() {}
    broadcast "Spieler ber\u00fchrt Geld";
    hide;
    play_sound_until_done "Collect";
}
