package com.example.tickets;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import org.junit.jupiter.api.Test;

class TicketServiceTest {

    private static final TicketAnswer GOOD = new TicketAnswer("The order is late.", "Delivery", "High", "Sorry for the delay.");

    private final PrivacyFilter filter = new PrivacyFilter();
    private final List<String> sent = new ArrayList<>();

    private TicketService service(AiClient client) {
        return new TicketService(filter, message -> {
            sent.add(message);
            return client.analyze(message);
        }, Duration.ZERO);
    }

    @Test
    void hidesPrivateDetails() {
        assertEquals("Email [email], call [phone], card [card number].",
                filter.clean("Email sara@example.com, call +1 555-010-1234, card 4111 1111 1111 1111."));
    }

    @Test
    void keepsOrderNumbersAndDates() {
        String text = "Order #48213907 was due on 2026-12-18 and cost $68.00.";
        assertEquals(text, filter.clean(text));
    }

    @Test
    void neverSendsAnEmailAddressToTheAi() {
        service(message -> GOOD).analyze("I am leo@example.com");
        assertEquals(List.of("I am [email]"), sent);
    }

    @Test
    void triesAgainOnceWhenTheAiIsBusy() {
        TicketAnswer answer = service(message -> {
            if (sent.size() == 1) {
                throw new AiException("busy", true);
            }
            return GOOD;
        }).analyze("Hello");
        assertEquals(GOOD, answer);
        assertEquals(2, sent.size());
    }

    @Test
    void stopsAfterOneRetry() {
        TicketService service = service(message -> {
            throw new AiException("busy", true);
        });
        assertThrows(AiException.class, () -> service.analyze("Hello"));
        assertEquals(2, sent.size());
    }

    @Test
    void doesNotRetryAWrongKey() {
        TicketService service = service(message -> {
            throw new AiException("error 401", false);
        });
        assertThrows(AiException.class, () -> service.analyze("Hello"));
        assertEquals(1, sent.size());
    }

    @Test
    void rejectsAnUnknownCategory() {
        TicketService service = service(message -> new TicketAnswer("Late", "Pizza", "High", "Sorry"));
        assertThrows(AiException.class, () -> service.analyze("Hello"));
    }

    @Test
    void rejectsAnIncompleteAnswer() {
        TicketService service = service(message -> new TicketAnswer(null, "Delivery", "High", " "));
        assertThrows(AiException.class, () -> service.analyze("Hello"));
    }
}
