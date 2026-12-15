/* Rev0 83A9CDC8: only CALL at 184EF2 (to 94B53).
 * EDI = main-menu object, EAX = 14, ECX = pad 441058.
 * The caller immediately tests AL. Do not install until owner lifetime
 * and all other bypass paths are qualified. Start is consumed, not mapped
 * to a Crystal action. No pad or native menu field writes. */
.intel_syntax noprefix
.code32
.text
.global ce_rev0_neo_menu_toggle_gate
.extern ce_neo_owner
ce_rev0_neo_menu_toggle_gate:
    pushfd
    cmp edi, 0x5a4b68
    jne .Lnative
    cmp dword ptr [ce_neo_owner], edi
    jne .Lnative
    cmp eax, 14
    jne .Lnative
    cmp ecx, 0x441058
    jne .Lnative
    xor eax, eax
    popfd
    ret
.Lnative:
    popfd
    jmp 0x94b53
.section .note.GNU-stack,"",@progbits
