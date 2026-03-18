hide;
set_x 90;
set_y -60;
set_size 50;
costumes "assets/d7974f9e15000c16222f94ee32d8227a.svg" as "balloon1-a", "assets/a2516ac2b8d7a348194908e630387ea9.svg" as "balloon1-b", "assets/63e5aea255610f9fdf0735e1e9a55a5c.svg" as "balloon1-c";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "Pop";
onflag {
    show;
    repeat 30 {
        wait 0.2;
        clone;
    }
    hide;
}
onclone {
    goto_random_position;
    wait 1;
    clone;
    delete_this_clone;
}
onclone {
    switch_costume "balloon1-c";
    forever {
        wait 0.2;
        next_costume;
    }
}
onflag {
    aktuelles_jahr = 2020;
    reset_timer;
    until timer() > random(5, 15) {}
    aktuelles_jahr += 1;
}
