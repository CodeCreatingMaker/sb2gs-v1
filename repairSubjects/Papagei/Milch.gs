set_x 171;
set_y 88;
set_size 50;
costumes "assets/aa5f1501805aa68d3ad74623f59e6135.svg" as "Milch-a", "assets/0f683f65c737bbcbb916df0895d8436e.svg" as "Milch-b", "assets/1fa49d62f8028a375470e7bac451e666.svg" as "Milch-c", "assets/4d3eabd3ef848b61c3120d796c274733.svg" as "Milch-d", "assets/6ec300ae45758eff12e9d47cf4f0d2a0.svg" as "Milch-e";
sounds "assets/5606722c6105f3c58f9689a958f5c45f.wav" as "glug";
onflag {
    switch_costume "Milch-a";
    until touching_mouse_pointer() {}
    switch_costume "Milch-c";
    wait 1;
    switch_costume "Milch-e";
}
