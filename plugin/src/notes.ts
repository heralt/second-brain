import type { TFile, Vault } from "obsidian";

export class Notes {
    private readonly vault: Vault;
    private inboxPath: string;

    constructor(vault: Vault, inboxPath: string) {
        this.vault = vault
        this.inboxPath = inboxPath
    }

    public getInboxNotes(): TFile[]{
        const files = this.vault.getMarkdownFiles()
        return files;
    }
}

