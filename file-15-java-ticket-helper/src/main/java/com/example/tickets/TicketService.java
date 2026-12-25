package com.example.tickets;

import java.time.Duration;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

@Service
public class TicketService {

    private final PrivacyFilter privacyFilter;
    private final AiClient aiClient;
    private final Duration retryDelay;

    @Autowired
    public TicketService(PrivacyFilter privacyFilter, AiClient aiClient) {
        this(privacyFilter, aiClient, Duration.ofSeconds(2));
    }

    TicketService(PrivacyFilter privacyFilter, AiClient aiClient, Duration retryDelay) {
        this.privacyFilter = privacyFilter;
        this.aiClient = aiClient;
        this.retryDelay = retryDelay;
    }

    public TicketAnswer analyze(String message) {
        TicketAnswer answer = askWithOneRetry(privacyFilter.clean(message));
        if (answer == null || !answer.isUsable()) {
            throw new AiException("The AI answer was incomplete.", false);
        }
        return answer;
    }

    private TicketAnswer askWithOneRetry(String message) {
        try {
            return aiClient.analyze(message);
        } catch (AiException ex) {
            if (!ex.isTemporary()) {
                throw ex; // a wrong key or a bad request will not fix itself
            }
            pause();
            return aiClient.analyze(message);
        }
    }

    private void pause() {
        try {
            Thread.sleep(retryDelay);
        } catch (InterruptedException ex) {
            Thread.currentThread().interrupt();
            throw new AiException("The request was stopped.", true);
        }
    }
}
