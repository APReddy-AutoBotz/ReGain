#ifndef __QNXNTO__
#error Compile this feasibility application with the QNX target SDK.
#endif

#include <stdio.h>
#include <sys/utsname.h>

int main(void) {
    struct utsname guest;
    if (uname(&guest) == -1) {
        perror("uname");
        return 1;
    }
    printf("ReGain native hello | %s %s %s\n", guest.sysname, guest.release, guest.machine);
    return 0;
}
