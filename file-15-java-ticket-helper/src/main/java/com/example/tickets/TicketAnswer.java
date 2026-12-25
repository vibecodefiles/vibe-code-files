package com.example.tickets;

import java.util.Set;

public record TicketAnswer(String summary, String category, String urgency, String suggestedReply) {

    static final Set<String> CATEGORIES = Set.of("Billing", "Delivery", "Technical", "Account", "Other");
    static final Set<String> URGENCY = Set.of("Low", "Medium", "High");

    /** AI can return anything, so check the answer before the app uses it. */
    boolean isUsable() {
        return hasText(summary) && hasText(suggestedReply)
                && category != null && CATEGORIES.contains(category)
                && urgency != null && URGENCY.contains(urgency);
    }

    private static boolean hasText(String value) {
        return value != null && !value.isBlank();
    }
}
