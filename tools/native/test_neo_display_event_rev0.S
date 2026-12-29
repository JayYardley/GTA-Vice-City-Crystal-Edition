/* Linux i386 fixture. Link stubs at the original handler addresses and
 * a synthetic main object at 0x5a4b68. Never include in an XBE. */
.intel_syntax noprefix
.code32
.text
.global _start
.macro run target, policy, page, r, h, ptr=0x5a4b68
    mov dword ptr [ce_neo_display_event_policy], \policy
    mov dword ptr [main_object+0x6b0], \page
    mov esi, \ptr
    mov edx, \ptr
    .ifc \target,ce_rev0_display_radar_event
    mov edx, 0x11223344
    .else
    mov esi, 0x55667788
    .endif
    mov ebx, esp
    mov eax, 0x99887766
    stc
    call \target
    jnc fail
    cmp esp, ebx
    jne fail
    cmp eax, 0x99887766
    jne fail
    cmp dword ptr [radars], \r
    jne fail
    cmp dword ptr [huds], \h
    jne fail
    .ifc \target,ce_rev0_display_radar_event
    cmp esi, \ptr
    jne fail
    .else
    cmp edx, \ptr
    jne fail
    .endif
.endm
_start:
    run ce_rev0_display_radar_event, 0, 6, 1, 0
    run ce_rev0_display_hud_event, 0, 6, 1, 1
    run ce_rev0_display_radar_event, 1, 6, 1, 2
    cmp edx, 0x5a4b68
    jne fail
    run ce_rev0_display_hud_event, 1, 6, 1, 2
    run ce_rev0_display_radar_event, 2, 6, 1, 2
    cmp edx, 0x11223344
    jne fail
    run ce_rev0_display_hud_event, 2, 6, 1, 2
    run ce_rev0_display_radar_event, 0xffffffff, 6, 1, 2
    run ce_rev0_display_hud_event, 0xffffffff, 6, 1, 2
    run ce_rev0_display_radar_event, 1, 5, 1, 2
    run ce_rev0_display_hud_event, 1, 5, 1, 2
    /* Non-main object: preserve vanilla behavior, even during remap. */
    run ce_rev0_display_radar_event, 1, 6, 2, 2, 0x12345678
    run ce_rev0_display_hud_event, 1, 6, 2, 3, 0x12345678
    /* Restore stock only after the native presentation is restored. */
    run ce_rev0_display_radar_event, 0, 6, 3, 3
    run ce_rev0_display_hud_event, 0, 6, 3, 4
    xor ebx, ebx
    jmp exit
fail:
    mov ebx, 1
exit:
    mov eax, 1
    int 0x80
.section .stub_radar,"ax"
    pushfd
    inc dword ptr [radars]
    popfd
    ret
.section .stub_hud,"ax"
    pushfd
    inc dword ptr [huds]
    popfd
    ret
.section .main_object,"aw",@nobits
main_object: .zero 0x6b4
.data
.balign 4
radars: .long 0
huds: .long 0
.section .note.GNU-stack,"",@progbits
