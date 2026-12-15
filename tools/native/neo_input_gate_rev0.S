/* Rev0 83A9CDC8: redirect ONLY 14 physical-input calls within 1830d0.
 * EAX = Neo object, EDX = button index, stack arg = event value; ret 4.
 * Other 1832e8 callers are intentionally untouched. Zero owner = vanilla.
 * Owner and actions must be linked into writable storage. Single frontend
 * thread only. Set/clear owner and drain actions at qualified boundaries.
 */
.intel_syntax noprefix
.code32
.text
.global ce_rev0_neo_input_gate
ce_rev0_neo_input_gate:
    pushfd
    test eax, eax
    jz .Lnative
    cmp dword ptr [ce_neo_owner], eax
    jne .Lnative
    cmp edx, 8
    ja .Lconsume
    bts dword ptr [ce_neo_actions], edx
.Lconsume:
    popfd
    ret 4
.Lnative:
    popfd
    jmp 0x1832e8
.data
.balign 4
.global ce_neo_owner, ce_neo_actions
ce_neo_owner: .long 0
ce_neo_actions: .long 0
.section .note.GNU-stack,"",@progbits
