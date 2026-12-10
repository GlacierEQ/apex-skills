structure StageReceipt where
  sequence : Nat
  previous : Nat
  monotonic : previous ≤ sequence

def Linked (left right : StageReceipt) : Prop :=
  left.sequence = right.previous

theorem linkedChainMonotonic
    (left right : StageReceipt)
    (hLinked : Linked left right) :
    left.sequence ≤ right.sequence := by
  rw [hLinked]
  exact right.monotonic

theorem linkedChainTransitive
    (a b c : StageReceipt)
    (hab : Linked a b)
    (hbc : Linked b c) :
    a.sequence ≤ c.sequence := by
  exact Nat.le_trans (linkedChainMonotonic a b hab) (linkedChainMonotonic b c hbc)
