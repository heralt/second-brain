import {Plugin, Notice} from "obsidian"
import {InboxWatcher} from "./notes";



export default class SecondBrain extends Plugin {
    private watcher?: InboxWatcher
    onload() {
        // Zodra Obsidian klaar is, tonen we de notities uit de testinbox in de console.
        this.app.workspace.onLayoutReady( async () => {
            this.watcher = new InboxWatcher(this.app.vault, "00 - inbox(test)")

            await this.watcher.scanInbox()
        })
        
            
        
        
    }

    onunload() {
        console.log("Second Brain is uitgeschakeld")
    }
}
