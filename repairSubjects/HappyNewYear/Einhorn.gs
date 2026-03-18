set_x -7;
set_y -57;
costumes "assets/dcbeac8e856c9ddd6c457376be6573c8.svg" as "unicorn 2";
sounds "assets/1cb60ecdb1075c8769cb346d5c2a22c7.wav" as "magic spell";
onflag {
    goto_back;
    set_size 100;
    say "Nicht mehr lange bis Neujahr!", 2;
    until "aktuelles Jahr" == 2021 {}
    say "Frohes neues Jahr!";
    change_size 80;
    goto_front;
}
