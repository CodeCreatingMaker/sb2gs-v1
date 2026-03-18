set_x -5.4518677937490345;
set_y 1.4110472164033023;
set_size 50;
point_in_direction 75;
costumes "assets/082f371c206f07d20e53595a9c69cc22.svg" as "parrot-a", "assets/036fad20b674197358f8c0b2dc64e17e.svg" as "parrot-b";
sounds "assets/18bd4b634a3f992a16b30344c7d810e0.wav" as "Bird";
onflag {
    switch_costume "parrot-b";
    goto -160, -40;
    point_in_direction 90;
    think "Am Baum w\u00e4chst Milch?", 1;
    turn_left 15;
    broadcast "Milch entdeckt";
}
on "Milch entdeckt" {
    forever {
        if touching_mouse_pointer() {
            say "Lecker!", 2;
            stop_all;
        }
        else {
            forever {
                next_costume;
                move 10;
                wait 0.1;
            }
        }
    }
}
