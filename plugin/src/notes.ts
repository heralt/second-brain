import type { TFile, Vault } from "obsidian";

export class InboxWatcher {
    private readonly vault: Vault;
    private readonly inboxPath: string;

    constructor(vault: Vault, inboxPath: string) {
        this.vault = vault
        this.inboxPath = inboxPath
    }

    public getInboxNotes(): TFile[]{
        const files = this.vault.getMarkdownFiles();
        return files.filter(file => file.parent?.path === this.inboxPath)
    }

    public async scanInbox(): Promise<void> {
        const files = this.getInboxNotes()

        for (const file of files) {
            const title = file.basename
            const content = await this.vault.read(file)
            if(content.trim() === "") {
                continue
            }
            console.log({title, content})
        }
    }
}

