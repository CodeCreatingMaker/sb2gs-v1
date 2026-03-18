set_x 66.94;
set_y 95.2;
set_size 50;
costumes "assets/26140bfe580ae9bfa93b43dba49005e1.svg" as "bananas";
onflag {
    set_size 50;
    forever {
        goto random(-230, 230), 170;
        wait 2;
        glide random(-230, 230), -170, 1;
    }
}
onflag {
    punkte = 0;
    forever {
        if touching_mouse_pointer() {
            punkte += 8;
        }
    }
}
