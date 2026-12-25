package com.example.tickets;

public class AiException extends RuntimeException {

    private final boolean temporary;

    public AiException(String message, boolean temporary) {
        super(message);
        this.temporary = temporary;
    }

    public boolean isTemporary() {
        return temporary;
    }
}
