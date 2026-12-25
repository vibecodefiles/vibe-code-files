package com.example.tickets;

import jakarta.validation.Valid;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class TicketController {

    private static final Logger log = LoggerFactory.getLogger(TicketController.class);

    private final TicketService ticketService;

    public TicketController(TicketService ticketService) {
        this.ticketService = ticketService;
    }

    @PostMapping("/api/tickets/analyze")
    public TicketAnswer analyze(@Valid @RequestBody TicketRequest request) {
        return ticketService.analyze(request.message());
    }

    @ExceptionHandler(AiException.class)
    ProblemDetail handleAiError(AiException ex) {
        log.warn("AI request failed: {}", ex.getMessage()); // never log the customer's message
        return ex.isTemporary()
                ? ProblemDetail.forStatusAndDetail(HttpStatus.SERVICE_UNAVAILABLE, "The AI service is busy. Please try again in a minute.")
                : ProblemDetail.forStatusAndDetail(HttpStatus.BAD_GATEWAY, "The AI could not read this message. Please review it yourself.");
    }
}
