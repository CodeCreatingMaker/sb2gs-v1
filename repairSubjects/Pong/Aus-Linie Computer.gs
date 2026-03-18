set_x 420;
set_y -10;
set_size 120;
point_in_direction 180;
costumes "assets/d73328ff97ce9a5535e7f9a352c01956.png" as "costume1";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop", "assets/a0406bc34cb3abea71f988dd191a3a4a.wav" as "buzzer", "assets/01f5372ddac43001a2db4c82d71f37bb.wav" as "zoop", "assets/d4f76ded6bccd765958d15b63804de55.wav" as "buzz whir", "assets/db480f6d5ae6d494dbb76ffb9bd995d5.wav" as "Win";
onflag {
    goto 420, -10;
    until touching_mouse_pointer() {}
    meine_punkte += 1;
    switch_backdrop "Galaxy";
    wait 0.1;
    stop_all;
}
