package com.example.tickets;

/** Tests can replace this with a fake version, so they never spend money. */
public interface AiClient {

    TicketAnswer analyze(String message);
}
