/* Clean Rev0 83A9CDC8. Replacement CALL targets for 184AAC and 184AC5.
 * Retail radar ABI: ESI=main; HUD ABI: EDX=main. No stack arguments.
 * Policy is an event-dispatch scope, not a persistent preference:
 * 0 = completely stock presentation/events, 1 = proved remapped HUD
 * row (frame 43), any other nonzero = block both old actions.
 * Set nonzero before any partial remap, and clear ONLY after complete
 * stock restoration. Value 1 requires live atomic visual/event binding
 * and current settled focus; do not infer it from an authored frame alone.
 * Same frontend thread, no nesting. The owner of the live native binding
 * must publish this word; this module does not establish that binding.
 */
.intel_syntax noprefix
.code32
.text
.global ce_rev0_display_radar_event, ce_rev0_display_hud_event
ce_rev0_display_radar_event:
    pushfd
    cmp esi, 0x5a4b68
    jne .Lradar_stock
    cmp dword ptr [ce_neo_display_event_policy], 0
    je .Lradar_stock
    cmp dword ptr [ce_neo_display_event_policy], 1
    jne .Lblocked
    cmp dword ptr [esi+0x6b0], 6
    jne .Lblocked
    /* Use the real two-state HUD handler, including its original HUD
     * selection update. The live visual binding must relocate that
     * selection object, NOT reinterpret the three-state radar object. */
    mov edx, esi
    popfd
    jmp 0x1855a1
.Lradar_stock:
    popfd
    jmp 0x18557d
ce_rev0_display_hud_event:
    pushfd
    cmp edx, 0x5a4b68
    jne .Lhud_stock
    cmp dword ptr [ce_neo_display_event_policy], 0
    jne .Lblocked
.Lhud_stock:
    popfd
    jmp 0x1855a1
.Lblocked:
    popfd
    ret
.data
.balign 4
.global ce_neo_display_event_policy
ce_neo_display_event_policy: .long 0
.section .note.GNU-stack,"",@progbits
