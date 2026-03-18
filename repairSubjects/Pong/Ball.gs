set_x -57.019575866179835;
set_y 101.25553387976845;
set_size 60;
point_in_direction 23;
costumes "assets/d4db2bc22ecaa62354ae95db7952181f.svg" as "ball-a", "assets/ce860b65ec9b5805e11f67eff973bceb.svg" as "ball-b", "assets/f781850728d0e7665f3142e5d65bf958.svg" as "ball-c", "assets/43dc1d231069e763ea2be2b7986f44e3.svg" as "ball-d", "assets/ecdf01acc92783575ff9a405b2414976.svg" as "ball-e", "assets/9c888173b6b7c6a6109c4f5149a6dbb4.svg" as "Sun";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop", "assets/9d30c38443691e9626d510546d98327c.wav" as "gong", "assets/a0406bc34cb3abea71f988dd191a3a4a.wav" as "buzzer", "assets/4b36eebf22be4667fc2f15b78c805b4c.wav" as "cheer";
onflag {
    goto -100, 0;
    point_in_direction random(20, 70);
    forever {
        if_on_edge_bounce;
        move 10;
    }
}
onflag {
    forever {
        if touching_mouse_pointer() or touching_mouse_pointer() {
            point_in_direction 360 - direction();
            move 20;
        }
    }
}
